# Hoja de registro — PF-07: cierre bloqueado por E3

RF13 (E3). Plan: [informe, 4.1](../../informe-proyecto-final.md#41-plan-de-pruebas). Se ejecuta dentro de los 30 min de PNF-05.

- Fecha: ____________  Responsables: ______________________________
- Skill abierta en el simulador (*Test → Development*). Barrera abierta antes de cada intento.
- Video (simulador y servo en cuadro): `docs/evidencias/proyecto-final/PF-07/video-cierre.mp4`
- Captura del Shadow tras cada intento (`reported.ultima_orden`): `PF-07/captura-shadow-<n>.png`

| # | Entrada | Hora de *"cierra la barrera"* | ¿Cerró? | `ultima_orden.resultado` | Ítem `order_rejected` (O6) | ¿Cumple? |
|---|---|---|---|---|---|---|
| 1 | Ocupada (< 15 cm) |  |  | esperado `bloqueada` |  |  |
| 2 | Ocupada |  |  | esperado `bloqueada` |  |  |
| 3 | Ocupada |  |  | esperado `bloqueada` |  |  |
| 4 | Libre (≥ 18 cm) |  |  | esperado `aceptada` | — |  |
| 5 | Libre |  |  | esperado `aceptada` | — |  |
| 6 | Libre |  |  | esperado `aceptada` | — |  |

Observaciones: ______________________________________________________________
