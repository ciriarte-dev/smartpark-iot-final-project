# Hoja de registro — Bloque 1: ventana de 30 min sin cortes (Proyecto Final)

Pruebas: PF-01, PF-02, PF-03, PF-04 y PNF-01. Procedimiento: [informe, sección 4.1](../../informe-proyecto-final.md#41-plan-de-pruebas-y-hojas-de-registro).

- Fecha: ____________  Responsables (maqueta / consola y simulador / registro): ______________________________
- Firmware (commit y marca de compilación Serial): __________________  Thing: `smartpark-grupo9-01`
- ESP32 reiniciado justo antes del bloque (S/N): ___  Modo inicial: ________
- Log serie: `pio device monitor -f time | tee docs/evidencias/proyecto-final/bloque-1/serial.txt`. Hora de inicio: ________ Hora de fin: ________
- Hora: la del PC (hh:mm:ss,d), la misma del log serie. Videos ≥ 30 fps con el reloj del PC en cuadro.
- Evidencia: `docs/evidencias/proyecto-final/<ID>/<ID>-<paso>-<descripción>`.

## 1. Inicio

| ID | Paso | Hora | Valor observado | ¿Cumple? | Evidencia |
|---|---|---|---|---|---|
| PNF-01 | `STATUS` inicial (`reconexiones=`, `Historico: MQTT local=`) |  |  |  |  |
| PF-01 | Generar PIN con `SmartParkPairingAdmin` y *"vincula mi parqueo con el codigo …"* |  |  |  |  |
| PNF-01 | HC-SR04 a 10 cm: 10 × `DISTANCE` (anotar los 10 valores) |  |  |  |  |
| PNF-01 | HC-SR04 a 20 cm: 10 × `DISTANCE` |  |  |  |  |
| PNF-01 | HC-SR04 a 30 cm: 10 × `DISTANCE` |  |  |  |  |

## 2. Consultas por voz (PF-01)

| Intent | Frase dicha | Respuesta de Alexa | ¿Cumple? |
|---|---|---|---|
| `ConsultarDisponiblesIntent` | *"cuántos espacios hay disponibles"* |  |  |
| `ConsultarOcupadosIntent` | *"cuántas plazas están ocupadas"* |  |  |
| `ConsultarEstacionamientoIntent` | *"está libre la plaza 2"* |  |  |
| `ConsultarVehiculoIntent` | *"hay un auto frente a la barrera"* |  |  |
| `ConsultarDistanciaIntent` | *"consulta la distancia"* |  |  |
| `EstadoBarreraIntent` | *"consulta el estado de la barrera"* |  |  |
| `ConsultarModoIntent` | *"en qué modo está el parqueo"* |  |  |
| `ConsultarAntirreboteIntent` | *"consulta el antirrebote"* |  |  |
| `CambiarAntirreboteIntent` | *"ajusta el antirrebote a 150 milisegundos"* (luego volver a 120) |  |  |
| `ActivarModoManualIntent` | *"activa el modo manual"* |  |  |

## 3. Barrera por voz en `manual` (PF-02, RNF4 ≤ 3,0 s)

t₀ = cuadro en que termina la frase; t₁ = cuadro en que el brazo se detiene. Δ = t₁ − t₀ en décimas.

| # | Frase | t₀ | t₁ | Δ (s) | `ultima_orden.resultado` | Origen en DynamoDB |
|---|---|---|---|---|---|---|
| 1 | *"abrir"* |  |  |  |  |  |
| 2 | *"cerrar"* |  |  |  |  |  |
| 3 | *"abrir"* |  |  |  |  |  |
| 4 | *"cerrar"* |  |  |  |  |  |
| 5 | *"abrir"* |  |  |  |  |  |
| 6 | *"cerrar"* |  |  |  |  |  |
| 7 | *"abrir"* |  |  |  |  |  |
| 8 | *"cerrar"* |  |  |  |  |  |
| 9 | *"abrir"* |  |  |  |  |  |
| 10 | *"cerrar"* |  |  |  |  |  |
| | **Media / máximo** | | | | | |

Antes de cada *"cerrar"*, la entrada debe estar libre (E3).

## 4. Reglas E1–E6 en `automatico` (PF-03)

*"activa el modo automático"* → hora: ________

**E1 · IR → LED (RNF3 ≥ 38/40, RNF9 ≤ 0,3 s).** 5 entradas y 5 salidas por plaza. Medir el tiempo en video en las 10 primeras.

| Plaza | Entradas OK (de 5) | Salidas OK (de 5) | Δ IR → LED de las medidas (s) |
|---|---|---|---|
| 1 |  |  |  |
| 2 |  |  |  |
| 3 |  |  |  |
| 4 |  |  |  |
| **Total / media / máx.** |  |  |  |

**E5 / E6 · Apertura y cierre automáticos (RNF9 ≤ 2,7 s y ≤ 1,2 s).** Con al menos una plaza libre. t_a = vehículo a < 15 cm; t_b = fin de la apertura; t_c = vehículo retirado (≥ 18 cm); t_d = fin del cierre.

| # | t_a | t_b | Δ apertura (s) | t_c | t_d | Δ cierre (s) | Origen `edge` en DynamoDB |
|---|---|---|---|---|---|---|---|
| 1 |  |  |  |  |  |  |  |
| 2 |  |  |  |  |  |  |  |
| 3 |  |  |  |  |  |  |  |
| 4 |  |  |  |  |  |  |  |
| 5 |  |  |  |  |  |  |  |
| 6 |  |  |  |  |  |  |  |
| 7 |  |  |  |  |  |  |  |
| 8 |  |  |  |  |  |  |  |
| 9 |  |  |  |  |  |  |  |
| 10 |  |  |  |  |  |  |  |
| **Media / máx.** |  |  |  |  |  |  |  |

| Regla | Caso | Hora | Resultado observado (LCD, servo, `ultima_orden`) | ¿Cumple? |
|---|---|---|---|---|
| E6 | Vehículo aparece durante un cierre automático → la barrera vuelve a abrir |  |  |  |
| E2 | 4 plazas ocupadas + vehículo en la entrada → no abre; LCD `APERTURA BLOQ.` |  |  |  |
| E2 | 4 plazas ocupadas + *"abrir"* → `bloqueada` |  |  |  |
| E3 | Objeto en la entrada + *"cerrar"* (barrera abierta) → `bloqueada` |  |  |  |

## 5. Almacenamiento (PF-04)

| Paso | Hora | Valor | ¿Cumple? | Evidencia |
|---|---|---|---|---|
| Publicar 4 eventos inválidos en `smartpark/smartpark-grupo9-01/history/v1` (cliente MQTT de la consola) |  | `history_invalid` en CloudWatch = |  |  |
| Exportar DynamoDB de la ventana con `export_history.py` |  | eventos = |  |  |
| Exportar el log de CloudWatch de `SmartParkHistoryProcessor` de la ventana |  |  |  |  |

Cálculo (después de la sesión): `eventId` publicados en el log serie = ___; presentes en DynamoDB = ___; faltantes = ___ (RNF7 ≥ 99 %). Plan B si el firmware no imprime el `eventId` (A1): huecos de `seq` por `bootId` en la exportación. Latencia `receivedAt` → fin del `PutItem`: media ___ s, máx. ___ s (RNF8 ≤ 5 s).

## 6. Cierre del bloque

| ID | Paso | Hora | Valor observado | ¿Cumple? | Evidencia |
|---|---|---|---|---|---|
| PF-01 | *"cambia mi vinculacion con el código …"* (PIN nuevo) |  |  |  |  |
| PF-01 | *"desvincula mi parqueo"* y *"consulta la distancia"* (debe pedir vincular) |  |  |  |  |
| PF-01 | Volver a vincular con un PIN nuevo |  |  |  |  |
| PNF-01 | `STATUS` final: reinicios = 0, reconexiones no provocadas = 0, sin bloqueos; ≥ 30 min |  |  |  |  |
