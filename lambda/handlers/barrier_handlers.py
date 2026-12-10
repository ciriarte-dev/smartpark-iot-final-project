from .common import IntentHandler, bound_device, say
from services.errors import UserError

BARRIER_REPROMPT = "Puedes decir consulta el estado de la barrera, consultar distancia o salir."
PENDING_CLOSE = "cierre_pendiente"
CLOSE_MESSAGES = {
    "aceptada": "El dispositivo aceptó la orden de cierre.",
    "bloqueada": "El dispositivo bloqueó el cierre. No puedo confirmar el motivo. Revisa la entrada antes de intentarlo de nuevo.",
    "vencida": "El dispositivo informó que la orden de cierre venció.",
    "no_disponible": "El dispositivo informó que la barrera no estaba disponible para cerrar.",
}
VEHICLE_BLOCK = (
    "No puedo cerrar la barrera. El dispositivo bloqueó la orden y reportó un vehículo en la entrada. "
    "Retíralo e inténtalo nuevamente."
)


class AbrirBarreraHandler(IntentHandler):
    intent_name = "AbrirBarreraIntent"

    def handle(self, handler_input):
        shadow, thing = bound_device(handler_input)
        handler_input.attributes_manager.session_attributes.pop(PENDING_CLOSE, None)
        shadow.set_barrier(thing, "abierta")
        return say(
            handler_input,
            "Solicité abrir la barrera. Puedes consultar su estado para conocer el último reporte del dispositivo.",
            keep_open=True, reprompt=BARRIER_REPROMPT,
        )


def close_message(handler_input, shadow, thing, order_id, *, include_position=False):
    result, vehicle, position = shadow.close_result(thing, order_id)
    if result is None:
        message = "Solicité cerrar la barrera. El dispositivo aún no ha confirmado el resultado."
    else:
        handler_input.attributes_manager.session_attributes.pop(PENDING_CLOSE, None)
        message = VEHICLE_BLOCK if vehicle else CLOSE_MESSAGES[result]
    if include_position and position:
        message += f" Según el último estado reportado, la barrera está {position}."
    return message


class CerrarBarreraHandler(IntentHandler):
    intent_name = "CerrarBarreraIntent"

    def handle(self, handler_input):
        shadow, thing = bound_device(handler_input)
        session = handler_input.attributes_manager.session_attributes
        session.pop(PENDING_CLOSE, None)
        order_id = shadow.set_barrier(thing, "cerrada")
        session[PENDING_CLOSE] = order_id
        return say(
            handler_input, close_message(handler_input, shadow, thing, order_id),
            keep_open=True, reprompt=BARRIER_REPROMPT,
        )


class EstadoBarreraHandler(IntentHandler):
    intent_name = "EstadoBarreraIntent"

    def handle(self, handler_input):
        shadow, thing = bound_device(handler_input)
        order_id = handler_input.attributes_manager.session_attributes.get(PENDING_CLOSE)
        if isinstance(order_id, str) and order_id:
            return say(
                handler_input, close_message(handler_input, shadow, thing, order_id, include_position=True),
                keep_open=True, reprompt=BARRIER_REPROMPT,
            )
        value = shadow.get_reported(thing, "barrera")
        if not isinstance(value, str) or value not in {"abierta", "cerrada"}:
            raise UserError("El dispositivo no ha informado un estado de barrera reconocido.")
        return say(handler_input, f"Según el último estado reportado, la barrera está {value}.", keep_open=True)
