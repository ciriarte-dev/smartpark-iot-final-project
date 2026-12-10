import csv
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
from zoneinfo import ZoneInfo

from botocore.exceptions import ClientError

import export_history as etl

MS = 1795000000000
LOCAL = ZoneInfo("America/La_Paz")
SCHEMA = {
    "Table": {
        "KeySchema": [{"AttributeName": key, "KeyType": kind} for key, kind in etl.KEY_SCHEMA.items()],
        "AttributeDefinitions": [{"AttributeName": key, "AttributeType": "S"} for key in etl.KEY_SCHEMA],
    }
}


def item(kind="sample", identifier="event-1", occurred=MS, *, thing="test-thing", data=None):
    return {
        "thingName": thing, "eventId": identifier, "eventKey": f"{occurred:013d}#{identifier}",
        "eventType": kind, "schemaVersion": "v1", "origin": "edge", "occurredAt": Decimal(occurred),
        "receivedAt": Decimal(occurred + 1), "data": data,
    }


def fake_table():
    client = Mock()
    client.describe_table.return_value = SCHEMA
    return SimpleNamespace(meta=SimpleNamespace(client=client), query=Mock(), scan=Mock())


class ExportTest(unittest.TestCase):
    def test_summary_separates_capacity_and_reports_missing_values(self):
        data, counts = etl.build_datasets([
            item("occupancy_changed", "old", data={"capacidad": 1, "slot": 1}),
            item("occupancy_changed", "current", data={"capacidad": 4, "slot": 1}),
            item("sample", "sample", data={"capacidad": 4, "distancia_cm": Decimal("12.4"),
                                            "vehiculo_detectado": False}),
            item("barrier_changed", "open", data={"actual": "abierta"}),
        ], LOCAL, None, MS, MS)
        profile = etl.dataset_profile(data, counts)
        self.assertEqual(profile["validEvents"], 4)
        self.assertEqual(profile["devices"], ["test-thing"])
        self.assertEqual(profile["countsByOrigin"], {"edge": 4})
        self.assertEqual(profile["occupancyChangesByCapacityAndSlot"], {"1": {"1": 1}, "4": {"1": 1}})
        self.assertEqual(profile["samplesByCapacity"], {"4": 1})
        self.assertEqual(profile["barrierMovementsByTarget"], {"abierta": 1})
        self.assertEqual(profile["missingByDataset"]["ocupacion"]["distancia_cm"], 2)
        self.assertEqual(profile["missingByDataset"]["muestras"]["vehiculo_detectado"], 0)

    def test_query_pagination_including_empty_page(self):
        table = fake_table()
        key = {"thingName": "test-thing", "eventKey": f"{MS:013d}#event-1"}
        table.query.side_effect = [
            {"Items": [], "LastEvaluatedKey": key}, {"Items": [item()]},
        ]
        rows, mode = etl.read_dynamodb(table, "test-thing", MS, MS)
        self.assertEqual(list(rows), [item()])
        self.assertEqual(mode, "Query")
        table.meta.client.describe_table.assert_called_once_with(TableName="SmartParkHistory")
        first, last = table.query.call_args_list
        self.assertEqual(first.kwargs["ExpressionAttributeValues"],
                         {":thing": "test-thing", ":start": f"{MS:013d}#", ":end": f"{MS:013d}#~"})
        self.assertEqual(last.kwargs["ExclusiveStartKey"], key)
        table.scan.assert_not_called()

    def test_scan_requires_opt_in_and_keeps_filters(self):
        table = fake_table()
        table.meta.client.describe_table.return_value = {
            "Table": {"KeySchema": [], "AttributeDefinitions": []},
        }
        with self.assertRaises(ValueError):
            etl.read_dynamodb(table, "test-thing", MS, MS)
        table.scan.side_effect = [{"LastEvaluatedKey": {"k": "1"}}, {"Items": [item()]}]
        rows, mode = etl.read_dynamodb(table, "test-thing", MS, MS + 1, allow_scan=True)
        self.assertEqual(mode, "Scan")
        self.assertEqual(len(list(rows)), 1)
        self.assertEqual(table.scan.call_count, 2)
        self.assertEqual(table.scan.call_args.kwargs["ExpressionAttributeValues"],
                         {":start": MS, ":end": MS + 1, ":thing": "test-thing"})

    def test_transforms_decimal_slots_origin_and_omits_identifiers(self):
        rows = [
            item("occupancy_changed", "occ", data={"slot": Decimal(1), "estado_anterior": "libre",
                 "slots": {"1": "ocupado", "2": "desconocido"}, "distancia_cm": Decimal("12.40"),
                 "vehiculo_detectado": False, "disponibles": Decimal(0)}),
            {**item("barrier_changed", "move", data={"anterior": "cerrada", "actual": "abierta",
                "posicion_estimada": True, "requestId": "private-order"}), "origin": "legado"},
            item("sample", "sample", data={"distancia_cm": None}),
        ]
        data, counters = etl.build_datasets(rows, LOCAL, None, MS, MS)
        occupancy = data["ocupacion"][0]
        self.assertEqual((occupancy["estado_actual"], occupancy["slot_2"], occupancy["slot_3"]),
                         ("ocupado", "desconocido", ""))
        self.assertEqual((occupancy["distancia_cm"], occupancy["vehiculo_detectado"], occupancy["disponibles"]),
                         ("12.40", "false", 0))
        self.assertEqual(data["barrera"][0]["origin"], "legado")
        self.assertNotIn("requestId", data["barrera"][0])
        self.assertEqual(data["muestras"][0]["distancia_cm"], "")
        self.assertEqual(counters["read"], 3)

    def test_dates_offsets_missing_receive_and_validation(self):
        self.assertEqual(etl.parse_bound("2026-11-20T00:00:00-04:00"),
                         etl.parse_bound("2026-11-20T04:00:00Z"))
        with self.assertRaises(Exception) as caught:
            etl.parse_bound("2026-11-20")
        self.assertIsInstance(caught.exception, etl.argparse.ArgumentTypeError)
        row = {**item(), "receivedAt": "invalid"}
        data, counters = etl.build_datasets([row], LOCAL, None, MS, MS)
        self.assertTrue(data["eventos"][0]["occurredAtUtc"].endswith("Z"))
        self.assertTrue(data["eventos"][0]["occurredAtLocal"].endswith("-04:00"))
        self.assertEqual(data["eventos"][0]["receivedAtUtc"], "")
        self.assertEqual(counters["missing_payload"], 1)
        self.assertEqual(counters["missing_received_at"], 1)
        self.assertIsNone(etl.as_ms(Decimal("NaN")))
        self.assertIsNone(etl.as_ms(Decimal("1.1")))

    def test_dedup_filters_and_reconciliation(self):
        rows = [
            item(), item(occurred=MS + 1), item(identifier="prueba-manual"),
            item(kind="order_rejected"), item(identifier="outside", occurred=MS + 2),
            item(thing="another-thing"), {**item(), "eventKey": "bad"},
        ]
        data, counts = etl.build_datasets(rows, LOCAL, "test-thing", MS, MS + 1)
        self.assertEqual(data["eventos"][0]["occurredAt"], MS)
        self.assertEqual(counts["duplicates"], 1)
        self.assertEqual(counts["conflicting_duplicates"], 1)
        self.assertEqual(counts["out_of_range"], 2)
        self.assertEqual(counts["read"], len(data["eventos"]) + sum(
            counts[key] for key in ("duplicates", "out_of_range", "invalid", "unsupported", "manual_test")
        ))
        self.assertEqual(len(data["eventos"]), sum(len(data[name]) for name in etl.KINDS.values()))

    def test_empty_csv_has_bom_and_replaces_previous_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp)
            data, _ = etl.build_datasets([item()], LOCAL, None, MS, MS)
            etl.write_export(output, data, {})
            data, _ = etl.build_datasets([], LOCAL, None, MS, MS)
            etl.write_export(output, data, {"empty": True})
            for name, header in etl.HEADERS.items():
                path = output / f"{name}.csv"
                self.assertTrue(path.read_bytes().startswith(b"\xef\xbb\xbf"))
                with path.open(encoding="utf-8-sig", newline="") as stream:
                    self.assertEqual(list(csv.reader(stream)), [list(header)])

    def test_console_evidence_read_uses_dynamodb_types(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "input.csv"
            row = item(data=None)
            row["data"] = json.dumps({"distancia_cm": {"N": "12.40"}, "note": {"S": "ocupación"}})
            with path.open("w", encoding="utf-8-sig", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=row)
                writer.writeheader()
                writer.writerow(row)
            loaded, = etl.read_evidence([path])
            self.assertEqual(loaded["data"]["distancia_cm"], Decimal("12.40"))
            self.assertEqual(loaded["data"]["note"], "ocupación")

    def test_access_denied_mid_query_keeps_previous_exports(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(etl.boto3, "Session") as session:
            output = Path(tmp)
            (output / "eventos.csv").write_text("previous", encoding="utf-8")
            table = fake_table()
            session.return_value.resource.return_value.Table.return_value = table
            table.query.side_effect = [
                {"Items": [item()], "LastEvaluatedKey": {"k": "1"}},
                ClientError({"Error": {"Code": "AccessDeniedException"}}, "Query"),
            ]
            errors = io.StringIO()
            with redirect_stderr(errors), redirect_stdout(io.StringIO()):
                status = etl.main(["--profile", "test", "--thing", "test-thing",
                                   "--from", "2000-01-01T00:00:00Z", "--to", "2027-01-01T00:00:00Z",
                                   "--output", tmp])
            self.assertEqual(status, 1)
            self.assertIn("AccessDeniedException", errors.getvalue())
            self.assertEqual((output / "eventos.csv").read_text(), "previous")
            session.assert_called_once_with(profile_name="test", region_name="us-east-1")
            session.return_value.resource.return_value.Table.assert_called_once_with("SmartParkHistory")


if __name__ == "__main__":
    unittest.main()
