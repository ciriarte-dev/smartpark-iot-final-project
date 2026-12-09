# Hoja de registro — PNF-04: respuesta de la lógica automática

RNF9 (E5, E6): apertura ≤ 2,7 s; cierre ≤ 1,2 s. Plan: [informe, 4.1](../../informe-proyecto-final.md#41-plan-de-pruebas). Se ejecuta dentro de los 30 min de PNF-05, en `automatico` y con plazas libres.

- Fecha: ____________  Responsables: ______________________________
- Fuente de tiempo: ☐ video ≥ 30 fps (`pts_time` de cada cuadro)  ☐ log serie (`SERVO inicio` / `SERVO fin_estimado`, `t_ms`)
- Evidencia en `docs/evidencias/proyecto-final/PNF-04/`: `video-apertura.mp4`, `video-cierre.mp4` y `mediciones.csv` (t₀, t₁ y Δ de cada repetición). Con trazas `SERVO`, el log es `PNF-05/serial.txt`

Apertura: t₀ = primer cuadro con el objeto quieto a < 15 cm; t₁ = barrera abierta (o `SERVO fin_estimado objetivo=ABRIR`). Cierre: t₀ = primer cuadro con el objeto retirado; t₁ = barrera cerrada (o `SERVO fin_estimado objetivo=CERRAR`).

| # | Apertura t₀ | Apertura t₁ | Δ apertura (s) | Cierre t₀ | Cierre t₁ | Δ cierre (s) |
|---|---|---|---|---|---|---|
| 1 |  |  |  |  |  |  |
| 2 |  |  |  |  |  |  |
| 3 |  |  |  |  |  |  |
| 4 |  |  |  |  |  |  |
| 5 |  |  |  |  |  |  |
| 6 |  |  |  |  |  |  |
| 7 |  |  |  |  |  |  |
| 8 |  |  |  |  |  |  |
| 9 |  |  |  |  |  |  |
| 10 |  |  |  |  |  |  |
| | | **Media / máximo** |  /  | | **Media / máximo** |  /  |
