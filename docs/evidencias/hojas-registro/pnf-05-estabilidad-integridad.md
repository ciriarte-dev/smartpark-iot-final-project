# Hoja de registro — PNF-05: estabilidad e integridad del periodo

RNF1 (≥ 30 min; 0 reinicios, 0 bloqueos) y RNF7 (integridad ≥ 99 % por `eventId`). Plan: [informe, 4.1](../../informe-proyecto-final.md#41-plan-de-pruebas).

- Fecha: ____________  Responsables: ______________________________
- **Reiniciar el ESP32 justo antes de empezar** (la conexión con AWS se corta a los 60 min conectados) y no reiniciarlo durante la prueba.
- Log serie: `pio device monitor -f time | tee docs/evidencias/proyecto-final/PNF-05/serial.txt`
- Exportación de DynamoDB del periodo (salida de `export_history.py`): `docs/evidencias/proyecto-final/PNF-05/eventos.csv` y `resumen.json`

## Estabilidad

| Dato | Valor |
|---|---|
| Hora de inicio / fin |  /  |
| Duración (min) |  |
| Banners `=== SmartPark V2 - ESP32 ===` después del inicio (reinicios) |  |
| Bloqueos (el log o la LCD dejan de actualizarse) |  |
| Reconexiones no provocadas (`reconexiones=` en `STATUS` al inicio y al final) |  /  |
| Pruebas hechas en el periodo | ☐ PF-06  ☐ PF-07  ☐ PNF-04 |

## Integridad por `eventId` (`bootId-seq`)

Método: ☐ `eventId` impresos en el log (A1)  ☐ huecos de `seq` en la exportación

| `bootId` | Primer `seq` | Último `seq` | Publicados (N) | En DynamoDB (M) | `seq` faltantes | Integridad M/N |
|---|---|---|---|---|---|---|
|  |  |  |  |  |  |  |

Observaciones: ______________________________________________________________
