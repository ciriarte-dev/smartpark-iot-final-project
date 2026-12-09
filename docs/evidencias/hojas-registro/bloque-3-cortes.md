# Hoja de registro — Bloque 3: cortes de red (Proyecto Final)

Prueba: PF-06 (RNF6, RNF10, E4). Procedimiento: [informe, sección 4.1](../../informe-proyecto-final.md#41-plan-de-pruebas-y-hojas-de-registro).

- Fecha: ____________  Responsables: ______________________________
- ESP32 reiniciado antes del bloque (S/N): ___  Modo al inicio: `automatico`
- Log serie: `pio device monitor -f time | tee docs/evidencias/proyecto-final/bloque-3/serial.txt`
- Cliente MQTT de la consola suscrito a `$aws/things/smartpark-grupo9-01/shadow/update/accepted` (captura por corte).

## 1. Cortes de 45 s con `desired.modo` pendiente (RNF6: t_rec ≤ 60 s, t_sinc ≤ 70 s)

En cada corte: apagar el router → durante el corte, cambiar el modo por voz (alternar *"activa el modo manual"* / *"activa el modo automático"*) y cubrir un IR → a los 45 s, encender el router (t₀). t_rec = `AWS MQTT/TLS conectado` − t₀; t_sinc = `update/accepted` con el `modo` nuevo − t₀.

| # | Apagado | Modo pedido | t₀ (vuelve la red) | `AWS MQTT/TLS conectado` | t_rec (s) | `modo` en `reported` | t_sinc (s) | LED/LCD durante el corte OK |
|---|---|---|---|---|---|---|---|---|
| 1 |  | manual |  |  |  |  |  |  |
| 2 |  | automatico |  |  |  |  |  |  |
| 3 |  | manual |  |  |  |  |  |  |
| 4 |  | automatico |  |  |  |  |  |  |
| 5 |  | manual |  |  |  |  |  |  |
| 6 |  | automatico |  |  |  |  |  |  |
| 7 |  | manual |  |  |  |  |  |  |
| 8 |  | automatico |  |  |  |  |  |  |
| 9 |  | manual |  |  |  |  |  |  |
| 10 |  | automatico |  |  |  |  |  |  |
| | **Media / máximo** | | | | | | | |

## 2. Operación sin conexión (RNF10) y orden vencida (E4)

| Caso | Pasos | Esperado | Hora | Observado | ¿Cumple? |
|---|---|---|---|---|---|
| E5/E6 sin red | Durante un corte, un ciclo de apertura y cierre automáticos | La barrera abre y cierra; los eventos se encolan |  |  |  |
| Cola al reconectar | Anotar `Historico: MQTT local` antes y después; transiciones hechas durante el corte = ___ | Los eventos del corte llegan a DynamoDB con su `occurredAt` del corte |  |  |  |
| E4 · orden vencida | En `manual`, con la red cortada, *"abrir"*; esperar > 30 s; restaurar la red | La barrera no se mueve; `ultima_orden.resultado = "vencida"` |  |  |  |
