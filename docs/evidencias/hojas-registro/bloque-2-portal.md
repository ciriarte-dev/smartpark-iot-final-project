# Hoja de registro — Bloque 2: portal cautivo (Proyecto Final)

Prueba: PF-05 (RF16, RNF13). Procedimiento: [informe, sección 4.1](../../informe-proyecto-final.md#41-plan-de-pruebas-y-hojas-de-registro) y [rf16-wifimanager.md](../../rf16-wifimanager.md).

- Fecha: ____________  Responsables: ______________________________
- Redes: A (actual) = ____________  B (segunda red de 2,4 GHz) = ____________ (no anotar contraseñas)
- ESP32 reiniciado antes del bloque (S/N): ___
- Log serie: `pio device monitor -f time | tee docs/evidencias/proyecto-final/bloque-2/serial.txt`
- Video del celular durante las configuraciones: `docs/evidencias/proyecto-final/PF-05/`

## 1. Tiempo de configuración (RNF13 ≤ 60 s)

`WIFI_CONFIG` → conectarse a `SmartPark-Config` → elegir la red (alternar A y B) → **Guardar**. t₀ = toque en **Guardar** (video); t₁ = `AWS MQTT/TLS conectado` en el log serie.

| # | Red | t₀ | `WiFi: perfil validado y guardado` | t₁ | Δ t₁ − t₀ (s) | ¿Cumple? |
|---|---|---|---|---|---|---|
| 1 | B |  |  |  |  |  |
| 2 | A |  |  |  |  |  |
| 3 | B |  |  |  |  |  |
| 4 | A |  |  |  |  |  |
| 5 | B |  |  |  |  |  |
| 6 | A |  |  |  |  |  |
| 7 | B |  |  |  |  |  |
| 8 | A |  |  |  |  |  |
| 9 | B |  |  |  |  |  |
| 10 | A |  |  |  |  |  |
| | **Media / máximo** | | | | | |

## 2. Casos de comportamiento

| Caso | Pasos | Esperado | Hora | Observado | ¿Cumple? |
|---|---|---|---|---|---|
| Clave incorrecta | En el portal, red A con clave errónea | El portal sigue abierto; el perfil anterior se conserva (`WIFI_STATUS`) |  |  |  |
| Red ausente | Conectado a A, apagar el router A | A los 15 s se abre el portal (`WiFi: portal SmartPark-Config activo`); a los 180 s se cierra; luego `WiFi: intentando red guardada` cada 30 s. Anotar las tres horas. |  |  |  |
| Red ausente → vuelve | Encender el router A durante los reintentos | Reconecta sin intervención; `AWS MQTT/TLS conectado` |  |  |  |
| Persistencia | Desconectar y reconectar la alimentación | Arranca con la última red guardada sin abrir el portal |  |  |  |
| Reapertura | `WIFI_CONFIG` con la red funcionando | Portal activo sin reprogramar |  |  |  |
| Borrado | `WIFI_RESET CONFIRM` | Borra el perfil y abre el portal; configurar A de nuevo |  |  |  |
| Control local | Durante el portal: cubrir un IR y un ciclo de barrera en `automatico` | LED, LCD y servo responden (E1–E6) |  |  |  |
