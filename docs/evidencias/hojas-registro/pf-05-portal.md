# Hoja de registro — PF-05: portal cautivo

RF16. Plan: [informe, 4.1](../../informe-proyecto-final.md#41-plan-de-pruebas). Detalle del portal: [rf16-wifimanager.md](../../rf16-wifimanager.md).

- Fecha: ____________  Responsables: ______________________________
- Firmware (commit): ____________  Red válida: ____________ (no anotar contraseñas)
- Log serie: `pio device monitor -f time | tee docs/evidencias/proyecto-final/PF-05/serial.txt`
- Video o capturas del celular: `docs/evidencias/proyecto-final/PF-05/video-celular.mp4` o `captura-<n>.png`

| # | Caso | Pasos | Esperado | Hora | Observado | ¿Cumple? |
|---|---|---|---|---|---|---|
| 1 | Configuración desde cero | `WIFI_RESET CONFIRM` → conectarse a `SmartPark-Config` → elegir la red válida → **Guardar** | `WiFi: perfil validado y guardado` y `AWS MQTT/TLS conectado` |  |  |  |
| 2 | Clave incorrecta | `WIFI_CONFIG` → la misma red con una clave errónea → **Guardar** | El portal sigue abierto; `WIFI_STATUS` conserva el perfil del caso 1 |  |  |  |
| 3 | Persistencia | Cerrar el portal; desconectar y reconectar la alimentación | Arranca con la red guardada sin abrir el portal |  |  |  |
| 4 | Reapertura sin reprogramar | `WIFI_CONFIG` con la red funcionando | `WiFi: portal SmartPark-Config activo` sin cargar firmware |  |  |  |

Observaciones: ______________________________________________________________
