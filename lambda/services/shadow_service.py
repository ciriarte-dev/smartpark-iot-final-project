"""Shadow clásico. Las confirmaciones usan una lectura sin sondeo."""
import json
import math
import time
from uuid import uuid4

from botocore.exceptions import BotoCoreError, ClientError

from .errors import MissingReportedField, ServiceError, UserError
from .validation import validate_thing

# Mantener en sincronía con IR_DEBOUNCE_MIN_MS e IR_DEBOUNCE_MAX_MS del firmware.
IR_DEBOUNCE_MIN_MS = 50
IR_DEBOUNCE_MAX_MS = 1000
PARKING_MODES = ("manual", "automatico")
# Contrato del ESP32 (AWS_ORDER_TTL_S en config.example.h).
BARRIER_ORDER_TTL_SECONDS = 30


class ShadowService:
    def __init__(self, iot_client, data_client_factory, max_age=180, clock=time.time):
        self.iot = iot_client
        self.data_client_factory = data_client_factory
        self.max_age = max_age
        self.clock = clock

    def describe_thing(self, thing):
        validate_thing(thing)
        try:
            self.iot.describe_thing(thingName=thing)
        except ClientError as exc:
            if exc.response.get("Error", {}).get("Code") == "ResourceNotFoundException":
                raise UserError("El dispositivo autorizado ya no existe. Contacta al administrador.") from exc
            raise ServiceError() from exc
        except BotoCoreError as exc:
            raise ServiceError() from exc

    def get_reported(self, thing, field, *nested):
        return self.get_reported_fields(thing, (field, *nested))[0]

    def get_reported_fields(self, thing, *paths):
        document = self._get_shadow(thing)
        now = self.clock()
        return tuple(self._reported_value(document, path, now)[0] for path in paths)

    def _get_shadow(self, thing):
        validate_thing(thing)
        try:
            result = self.data_client_factory().get_thing_shadow(thingName=thing)
            body = result["payload"]
            try:
                raw = body.read(65537)
            finally:
                body.close()
            if len(raw) > 65536:
                raise ValueError("size")

            def reject_constant(_):
                raise ValueError("nonfinite")

            return json.loads(raw, parse_constant=reject_constant)
        except ClientError as exc:
            if exc.response.get("Error", {}).get("Code") == "ResourceNotFoundException":
                raise UserError("El dispositivo todavía no tiene un Shadow disponible.") from exc
            raise ServiceError() from exc
        except BotoCoreError as exc:
            raise ServiceError() from exc
        except (KeyError, TypeError, ValueError, UnicodeError, AttributeError) as exc:
            raise UserError("No tengo un dato reportado válido y reciente del dispositivo.") from exc

    def _reported_value(self, document, path, now):
        try:
            value = document["state"]["reported"]
            metadata = document["metadata"]["reported"]
            for key in path:
                try:
                    value = value[key]
                except KeyError as exc:
                    raise MissingReportedField() from exc
                metadata = metadata[key]
            timestamp = metadata["timestamp"]
            if type(timestamp) not in (int, float) or not math.isfinite(timestamp):
                raise ValueError("timestamp")
            if not -30 <= now - timestamp <= self.max_age:
                raise UserError("El último dato del dispositivo está desactualizado. No puedo confirmar su estado actual.")
            return value, timestamp
        except (KeyError, TypeError, ValueError, AttributeError, OverflowError) as exc:
            raise UserError("No tengo un dato reportado válido y reciente del dispositivo.") from exc

    def set_barrier(self, thing, state):
        if state not in {"abierta", "cerrada"}:
            raise ValueError("Unsupported barrier target")
        order_id = uuid4().hex
        issued_ms = int(self.clock() * 1000)
        self._update_desired(thing, {"barrera": None, "orden_barrera": {
            "id": order_id, "objetivo": state, "origen": "voz",
            "solicitada_ms": issued_ms, "vence_s": issued_ms // 1000 + BARRIER_ORDER_TTL_SECONDS,
        }})
        return order_id

    def close_result(self, thing, order_id):
        """One GET. A failed read never turns an already submitted command into a failed write."""
        try:
            doc = self._get_shadow(thing)
        except UserError:
            return None, False, None
        now = self.clock()
        result, vehicle = self._close_outcome(doc, now, order_id)
        try:
            position, _ = self._reported_value(doc, ("barrera",), now)
        except UserError:
            position = None
        return result, vehicle, position if position in ("abierta", "cerrada") else None

    def _close_outcome(self, doc, now, order_id):
        try:
            identifier, order_at = self._reported_value(doc, ("ultima_orden", "id"), now)
            if identifier != order_id:
                return None, False
            result, result_at = self._reported_value(doc, ("ultima_orden", "resultado"), now)
            target, _ = self._reported_value(doc, ("ultima_orden", "objetivo"), now)
            origin, _ = self._reported_value(doc, ("ultima_orden", "origen"), now)
            if target != "cerrada" or origin != "voz" or result_at != order_at:
                return None, False
        except UserError:
            return None, False
        if result in ("aceptada", "vencida", "no_disponible"):
            return result, False
        if result != "bloqueada":
            return None, False
        try:
            present, presence_at = self._reported_value(doc, ("vehiculo_detectado",), now)
            distance, distance_at = self._reported_value(doc, ("distancia_cm",), now)
            same_report = order_at == presence_at == distance_at
            valid_distance = type(distance) in (int, float) and 2 <= distance <= 400
            return result, present is True and same_report and valid_distance
        except UserError:
            return result, False

    def set_mode(self, thing, mode):
        if mode not in PARKING_MODES:
            raise ValueError("Unsupported parking mode")
        self._update_desired(thing, {"modo": mode})

    def set_debounce(self, thing, milliseconds):
        if type(milliseconds) is not int or not IR_DEBOUNCE_MIN_MS <= milliseconds <= IR_DEBOUNCE_MAX_MS:
            raise ValueError("Unsupported IR debounce")
        self._update_desired(thing, {"parametros_auto": {"antirrebote_ir_ms": milliseconds}})

    def _update_desired(self, thing, patch):
        validate_thing(thing)
        payload = json.dumps({"state": {"desired": patch}}, separators=(",", ":")).encode()
        try:
            response = self.data_client_factory().update_thing_shadow(thingName=thing, payload=payload)
            body = response.get("payload")
            if body is not None:
                body.close()
        except (BotoCoreError, ClientError) as exc:
            raise ServiceError() from exc
