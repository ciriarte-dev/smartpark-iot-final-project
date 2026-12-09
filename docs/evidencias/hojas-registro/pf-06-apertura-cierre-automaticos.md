# Hoja de registro — PF-06: apertura y cierre automáticos

RF13 (E2, E5, E6). Plan: [informe, 4.1](../../informe-proyecto-final.md#41-plan-de-pruebas). Se ejecuta dentro de los 30 min de PNF-05.

- Fecha: ____________  Responsables: ______________________________
- `reported.modo = automatico` (S/N): ___  Objeto: ____________
- Video: `docs/evidencias/proyecto-final/PF-06/video-ciclos.mp4` y `video-lleno.mp4`. Log serie y exportación: los de PNF-05 (`PNF-05/serial.txt`, `PNF-05/eventos.csv`)

## Ciclos con plazas libres

Objeto a < 15 cm del HC-SR04 → debe abrir. Retirarlo a ≥ 18 cm → debe cerrar.

| # | Libres | Hora objeto | ¿Abre? (`SERVO inicio objetivo=ABRIR`) | Hora retiro | ¿Cierra? (`SERVO inicio objetivo=CERRAR`) | `barrier_changed` con `origin = edge` | ¿Cumple? |
|---|---|---|---|---|---|---|---|
| 1 |  |  |  |  |  |  |  |
| 2 |  |  |  |  |  |  |  |
| 3 |  |  |  |  |  |  |  |

## Parqueo lleno (E2)

| Libres | Hora objeto | LCD fila 1 (esperado `APERTURA BLOQ.`) | ¿La barrera se movió? (esperado: no) | ¿Cumple? |
|---|---|---|---|---|
| 0 |  |  |  |  |

Observaciones: ______________________________________________________________
