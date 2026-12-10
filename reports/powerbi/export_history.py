#!/usr/bin/env python3
"""Export SmartParkHistory to a private set of normalized Power BI CSVs."""
import argparse
import csv
import json
import re
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from tempfile import TemporaryDirectory
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import boto3
from boto3.dynamodb.types import TypeDeserializer
from botocore.exceptions import BotoCoreError, ClientError

REGION = "us-east-1"
TABLE = "SmartParkHistory"
KEY_SCHEMA = {"thingName": "HASH", "eventKey": "RANGE"}
THINGS = re.compile(r"[A-Za-z0-9:_-]{1,128}")
EVENT_IDS = re.compile(r"[A-Za-z0-9_-]{1,64}")
KINDS = {"occupancy_changed": "ocupacion", "barrier_changed": "barrera", "sample": "muestras"}
ORIGINS = {"edge", "voz", "nube", "legado"}
SLOTS = {"libre", "ocupado", "desconocido"}
EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
MAX_MS = 9_999_999_999_999
COMMON = (
    "thingName", "eventKey", "eventId", "eventType", "origin", "schemaVersion",
    "occurredAt", "receivedAt", "occurredAtUtc", "receivedAtUtc",
    "occurredAtLocal", "receivedAtLocal", "occurredDateLocal",
)
SNAPSHOT = tuple(f"slot_{index}" for index in range(1, 5)) + (
    "capacidad", "ocupados", "disponibles", "modo", "distancia_cm", "vehiculo_detectado",
)
HEADERS = {
    "eventos": COMMON,
    "ocupacion": COMMON + ("slot", "estado_anterior", "estado_actual") + SNAPSHOT,
    "barrera": COMMON + ("anterior", "actual", "posicion_estimada"),
    "muestras": COMMON + SNAPSHOT,
}
ATTRIBUTES = COMMON[:8] + ("data",)


def as_ms(value):
    """Accept DynamoDB's integral Decimal or the numeric text in console CSVs."""
    if not isinstance(value, (int, Decimal, str)) or isinstance(value, bool):
        return None
    try:
        parsed = Decimal(value)
        if 0 <= parsed <= MAX_MS and parsed == parsed.to_integral_value():
            return int(parsed)
    except InvalidOperation:
        pass
    return None


def parse_bound(value):
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if dt.utcoffset() is None or dt.microsecond % 1000:
            raise ValueError
        delta = dt - EPOCH
        result = delta // timedelta(milliseconds=1)
        if 0 <= result <= MAX_MS:
            return result
    except (ValueError, OverflowError):
        pass
    raise argparse.ArgumentTypeError("usa fecha ISO 8601 con zona y precisión máxima de milisegundos")


def read_dynamodb(table, thing, start, end, *, allow_scan=False):
    description = table.meta.client.describe_table(TableName=TABLE)["Table"]
    keys = {entry["AttributeName"]: entry["KeyType"] for entry in description["KeySchema"]}
    types = {entry["AttributeName"]: entry["AttributeType"] for entry in description["AttributeDefinitions"]}
    can_query = keys == KEY_SCHEMA and all(types.get(key) == "S" for key in KEY_SCHEMA)
    names = {f"#{name}": name for name in ATTRIBUTES}
    args = {"ProjectionExpression": ",".join(names), "ExpressionAttributeNames": names}
    if thing and can_query:
        operation = table.query
        args["KeyConditionExpression"] = "#thingName = :thing AND #eventKey BETWEEN :start AND :end"
        args["ExpressionAttributeValues"] = {
            ":thing": thing, ":start": f"{start:013d}#", ":end": f"{end:013d}#~",
        }
        mode = "Query"
    else:
        if not allow_scan:
            raise ValueError("Query requiere thingName y claves compatibles. Usa --allow-scan para autorizar Scan.")
        operation = table.scan
        args["FilterExpression"] = "#occurredAt BETWEEN :start AND :end"
        args["ExpressionAttributeValues"] = {":start": start, ":end": end}
        if thing:
            args["FilterExpression"] += " AND #thingName = :thing"
            args["ExpressionAttributeValues"][":thing"] = thing
        mode = "Scan"
    return read_pages(operation, args), mode


def read_pages(operation, args):
    while True:
        page = operation(**args)
        yield from page.get("Items", ())
        key = page.get("LastEvaluatedKey")
        if not key:
            return
        args["ExclusiveStartKey"] = key


def read_evidence(paths):
    decoder = TypeDeserializer()
    for path in paths:
        with path.open(encoding="utf-8-sig", newline="") as source:
            rows = csv.DictReader(source)
            if not {"thingName", "eventId", "eventKey", "eventType", "occurredAt", "data"}.issubset(rows.fieldnames or ()):
                raise ValueError(f"El archivo {path.name} no tiene los encabezados de una exportación histórica.")
            for row in rows:
                try:
                    row["data"] = decoder.deserialize({"M": json.loads(row["data"] or "{}")})
                except (TypeError, ValueError, AttributeError, KeyError, IndexError, ArithmeticError):
                    row["data"] = None
                yield row


def timestamp(epoch_ms, tz):
    if epoch_ms is None:
        return ""
    value = (EPOCH + timedelta(milliseconds=epoch_ms)).astimezone(tz)
    return value.isoformat(timespec="milliseconds").replace("+00:00", "Z")


def pick(value, choices):
    return value if isinstance(value, str) and value in choices else ""


def integer(value, lower, upper):
    parsed = as_ms(value)
    return parsed if parsed is not None and lower <= parsed <= upper else ""


def boolean(value):
    return str(value).lower() if type(value) is bool else ""


def distance(value):
    if isinstance(value, Decimal) and value.is_finite() and 2 <= value <= 400:
        return format(value, "f")
    return str(value) if type(value) is int and 2 <= value <= 400 else ""


def normalize(row, local, thing, start, end):
    device, identifier = row.get("thingName"), row.get("eventId")
    kind, occurred = row.get("eventType"), as_ms(row.get("occurredAt"))
    if not isinstance(device, str) or not THINGS.fullmatch(device):
        return "invalid", None
    if not isinstance(identifier, str) or not EVENT_IDS.fullmatch(identifier) or occurred is None:
        return "invalid", None
    if (thing and device != thing) or not start <= occurred <= end:
        return "out_of_range", None
    if identifier.lower().startswith("prueba"):
        return "manual_test", None
    if not isinstance(kind, str) or kind not in KINDS or row.get("schemaVersion") != "v1":
        return "unsupported", None
    event_key = f"{occurred:013d}#{identifier}"
    if row.get("eventKey") != event_key:
        return "invalid", None
    received = as_ms(row.get("receivedAt"))
    occurred_local = timestamp(occurred, local)
    common = {
        "thingName": device, "eventKey": event_key, "eventId": identifier, "eventType": kind,
        "origin": pick(row.get("origin"), ORIGINS), "schemaVersion": "v1",
        "occurredAt": occurred, "receivedAt": received,
        "occurredAtUtc": timestamp(occurred, timezone.utc), "receivedAtUtc": timestamp(received, timezone.utc),
        "occurredAtLocal": occurred_local, "receivedAtLocal": timestamp(received, local),
        "occurredDateLocal": occurred_local[:10],
    }
    payload = row.get("data")
    data = payload if isinstance(payload, dict) else {}
    if kind == "barrier_changed":
        states = {"abierta", "cerrada"}
        detail = {
            "anterior": pick(data.get("anterior"), states | {"desconocida"}),
            "actual": pick(data.get("actual"), states),
            "posicion_estimada": boolean(data.get("posicion_estimada")),
        }
    else:
        slots = data.get("slots")
        slots = slots if isinstance(slots, dict) else {}
        detail = {f"slot_{index}": pick(slots.get(str(index)), SLOTS) for index in range(1, 5)}
        detail.update(
            capacidad=integer(data.get("capacidad"), 1, 4), ocupados=integer(data.get("ocupados"), 0, 4),
            disponibles=integer(data.get("disponibles"), 0, 4),
            modo=pick(data.get("modo"), {"manual", "automatico"}),
            distancia_cm=distance(data.get("distancia_cm")), vehiculo_detectado=boolean(data.get("vehiculo_detectado")),
        )
        if kind == "occupancy_changed":
            slot = integer(data.get("slot"), 1, 4)
            detail.update(slot=slot, estado_anterior=pick(data.get("estado_anterior"), SLOTS),
                          estado_actual=pick(slots.get(str(slot)), SLOTS))
    return "accepted", (common, detail, not isinstance(payload, dict))


def build_datasets(rows, local, thing, start, end):
    counters = Counter(dict.fromkeys((
        "read", "duplicates", "conflicting_duplicates", "manual_test", "invalid",
        "unsupported", "out_of_range", "missing_payload", "missing_received_at",
    ), 0))
    by_id = {}
    for raw in rows:
        counters["read"] += 1
        status, event = normalize(raw, local, thing, start, end)
        if event is None:
            counters[status] += 1
            continue
        common, detail, _ = event
        identity = (common["thingName"], common["eventId"])
        previous = by_id.get(identity)
        if previous is not None:
            counters["duplicates"] += 1
            if (previous[0]["eventKey"], previous[1]) != (common["eventKey"], detail):
                counters["conflicting_duplicates"] += 1
            if duplicate_order(previous) <= duplicate_order(event):
                continue
        by_id[identity] = event
    datasets = {name: [] for name in HEADERS}
    for common, detail, missing_payload in sorted(
        by_id.values(), key=lambda event: (event[0]["occurredAt"], event[0]["thingName"], event[0]["eventId"])
    ):
        counters["missing_payload"] += missing_payload
        counters["missing_received_at"] += common["receivedAt"] is None
        datasets["eventos"].append(common)
        datasets[KINDS[common["eventType"]]].append({**common, **detail})
    return datasets, dict(counters)


def duplicate_order(event):
    common, detail, _ = event
    received = common["receivedAt"]
    return (received if received is not None else MAX_MS + 1, common["eventKey"],
            json.dumps((common, detail), sort_keys=True))


def dataset_profile(datasets, counters):
    events = datasets["eventos"]
    occupancy = datasets["ocupacion"]
    samples = datasets["muestras"]
    barrier = datasets["barrera"]
    warnings = [
        "La capacidad consta en las transiciones de ocupación y las muestras. La barrera no informa capacidad.",
        "Los eventos no identifican por sí solos la versión del proyecto ni vinculan una apertura a un vehículo.",
    ]
    missing = {}
    for name, rows in (("ocupacion", occupancy), ("muestras", samples)):
        missing[name] = {field: sum(row[field] == "" for row in rows)
                         for field in ("capacidad", "distancia_cm", "vehiculo_detectado")}
        if any(missing[name].values()):
            warnings.append(f"{name}.csv contiene campos vacíos. Una lectura ausente no indica paso libre.")
    for field, label in (("missing_payload", "sin detalle"), ("missing_received_at", "sin hora de recepción")):
        if counters[field]:
            warnings.append(f"{counters[field]} eventos conservados {label}.")
    if any(row["capacidad"] == 1 for row in occupancy + samples):
        warnings.append("Filtra capacidad = 4 antes de calcular los indicadores de la configuración actual.")
    return {
        "validEvents": len(events),
        "devices": sorted({row["thingName"] for row in events}),
        "countsByEventType": dict(Counter(row["eventType"] for row in events)),
        "countsByOrigin": dict(Counter(row["origin"] or "sin_dato" for row in events)),
        "occupancyChangesBySlot": dict(Counter(str(row["slot"]) or "sin_dato" for row in occupancy)),
        "occupancyChangesByCapacityAndSlot": {
            str(capacity) or "sin_dato": dict(Counter(str(row["slot"]) or "sin_dato"
                                                     for row in occupancy if row["capacidad"] == capacity))
            for capacity in (*range(1, 5), "")
            if any(row["capacidad"] == capacity for row in occupancy)
        },
        "samplesByCapacity": dict(Counter(str(row["capacidad"]) or "sin_dato" for row in samples)),
        "barrierMovementsByTarget": dict(Counter(row["actual"] or "sin_dato" for row in barrier)),
        "missingByDataset": missing,
        "warnings": warnings,
    }


def write_export(output, datasets, summary):
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output, prefix=".export-") as stage:
        staged = Path(stage)
        for name, columns in HEADERS.items():
            with (staged / f"{name}.csv").open("w", encoding="utf-8-sig", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=columns)
                writer.writeheader()
                writer.writerows(datasets[name])
        (staged / "resumen.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        for filename in [*(f"{name}.csv" for name in HEADERS), "resumen.json"]:
            (staged / filename).replace(output / filename)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--profile", help="Perfil local de AWS con permisos de lectura")
    source.add_argument("--evidence", type=Path, nargs="+", help="Exportaciones originales de DynamoDB")
    parser.add_argument("--thing", help="thingName exacto")
    parser.add_argument("--from", dest="start", required=True, type=parse_bound, help="Inicio inclusivo ISO 8601")
    parser.add_argument("--to", dest="end", required=True, type=parse_bound, help="Fin inclusivo ISO 8601")
    parser.add_argument("--allow-scan", action="store_true", help="Autoriza Scan si no se puede usar Query")
    parser.add_argument("--zone", default="America/La_Paz", help="Zona para las columnas de hora local")
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parent / "data")
    args = parser.parse_args(argv)
    if args.start > args.end or (args.thing and not THINGS.fullmatch(args.thing)):
        parser.error("rango invertido o thingName inválido")
    try:
        local = ZoneInfo(args.zone)
        if args.profile:
            session = boto3.Session(profile_name=args.profile, region_name=REGION)
            table = session.resource("dynamodb", region_name=REGION).Table(TABLE)
            rows, mode = read_dynamodb(table, args.thing, args.start, args.end, allow_scan=args.allow_scan)
            provenance = {"source": "dynamodb", "table": TABLE, "region": REGION, "readMode": mode}
        else:
            rows = read_evidence(args.evidence)
            provenance = {"source": "evidence_csv", "files": [path.name for path in args.evidence]}
        datasets, counters = build_datasets(rows, local, args.thing, args.start, args.end)
        events = datasets["eventos"]
        summary = {
            **provenance, "exportedAtUtc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "timezone": args.zone, "thingFilter": args.thing,
            "requestedFromUtc": timestamp(args.start, timezone.utc), "requestedToUtc": timestamp(args.end, timezone.utc),
            "firstOccurredAtUtc": events[0]["occurredAtUtc"] if events else None,
            "lastOccurredAtUtc": events[-1]["occurredAtUtc"] if events else None,
            "firstOccurredAtLocal": events[0]["occurredAtLocal"] if events else None,
            "lastOccurredAtLocal": events[-1]["occurredAtLocal"] if events else None,
            "rowsByDataset": {name: len(data) for name, data in datasets.items()},
            "counters": counters,
            **dataset_profile(datasets, counters),
        }
        write_export(args.output, datasets, summary)
        print(json.dumps(summary, ensure_ascii=False))
        return 0
    except ClientError as error:
        code = error.response.get("Error", {}).get("Code", "desconocido")
        print(f"AWS rechazó {error.operation_name} ({code}). Verifica región, perfil y permisos de lectura.", file=sys.stderr)
    except BotoCoreError as error:
        print(f"No se pudo acceder a AWS ({type(error).__name__}). Verifica el perfil y su sesión.", file=sys.stderr)
    except (ValueError, OSError, ZoneInfoNotFoundError, csv.Error) as error:
        print(f"No se completó la exportación: {error}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
