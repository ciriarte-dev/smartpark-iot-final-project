# Hoja de registro — PNF-06: actualidad de los reportes

RNF14 (demo: máx ≤ 5 min). Plan: [informe, 4.1](../../informe-proyecto-final.md#41-plan-de-pruebas).

- Fecha: ____________  Responsables: ______________________________
- Evidencia en `docs/evidencias/proyecto-final/PNF-06/`: `resumen-<n>.json` de cada exportación y `captura-<n>.png` de la página 1 tras **Actualizar** (n = 01 a 10)

Cada repetición: generar un evento (cubrir un IR) → `export_history.py` → **Actualizar** en Power BI → anotar cuándo se ve el evento. t₀ = `receivedAt` del último evento (`resumen.json` o CSV); t₁ = hora en que el evento se ve en el reporte.

| # | t₀ `receivedAt` | Hora de la exportación | Hora de **Actualizar** | t₁ visible | Δ = t₁ − t₀ (s) | ¿≤ 300 s? |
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
| | | | | **Media / máximo** |  /  |  |
