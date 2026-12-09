# Hoja de registro — PNF-03: tiempo de configuración de red

RNF13 (máx ≤ 60 s). Plan: [informe, 4.1](../../informe-proyecto-final.md#41-plan-de-pruebas).

- Fecha: ____________  Responsables: ______________________________
- Log serie con hora del PC: `pio device monitor -f time | tee docs/evidencias/proyecto-final/PNF-03/serial.txt`
- Video del celular con el reloj del PC en cuadro (para t₀): `docs/evidencias/proyecto-final/PNF-03/video-celular.mp4`
- Reiniciar el ESP32 antes de empezar (límite de 60 min conectados).

Cada repetición: `WIFI_CONFIG` → conectarse a `SmartPark-Config` → elegir la red → **Guardar**. t₀ = toque en **Guardar**; t₁ = `AWS MQTT/TLS conectado`. Tiempos en décimas de segundo.

| # | t₀ (hh:mm:ss,s) | t₁ (hh:mm:ss,s) | Δ = t₁ − t₀ (s) | ¿≤ 60 s? |
|---|---|---|---|---|
| 1 |  |  |  |  |
| 2 |  |  |  |  |
| 3 |  |  |  |  |
| 4 |  |  |  |  |
| 5 |  |  |  |  |
| 6 |  |  |  |  |
| 7 |  |  |  |  |
| 8 |  |  |  |  |
| 9 |  |  |  |  |
| 10 |  |  |  |  |
| | | **Media / máximo** |  /  |  |
