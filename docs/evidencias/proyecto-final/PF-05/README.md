# PF-05 — Portal cautivo

**Requisito:** RF16 · **Hoja de registro:** [pf-05-portal.md](../../hojas-registro/pf-05-portal.md) · **Plan de pruebas:** [informe, sección 4.1](../../../informe-proyecto-final.md#41-plan-de-pruebas)

**Responsable:** Henry (autor de los commits de esta evidencia) · **Fecha:** 9-Dic-2026 · **Commit del firmware probado:** no registrado; el firmware de `main` no cambia desde `fc0aa` (6-Dic-2026)

## Objetivo y entorno

Comprobar la configuración de red del ESP32 DOIT DevKit V1 mediante el portal cautivo WiFiManager desde un iPhone. La prueba cubre el acceso a `SmartPark-Config`, el envío de la configuración Wi‑Fi, el manejo de una clave incorrecta, la persistencia tras reiniciar y la reapertura sin reprogramar.

## Procedimiento observado

1. El iPhone abrió el portal WiFiManager de `SmartPark-Config` en `192.168.4.1`.
2. Se abrió **Configure WiFi**, se seleccionó una red y se envió el formulario con **Save**. El portal mostró **Saving Credentials** y anunció un intento de conexión.
3. Se seleccionó una segunda red, se volvió a enviar el formulario y se regresó a la pantalla de selección. En la última captura de ese formulario, el portal aún indicaba **Not connected**.
4. Se consultó la pantalla Wi‑Fi del iPhone, donde `SmartPark-Config` figuraba entre sus redes conocidas. Esa lista corresponde al teléfono.

Las copias publicables usan máscaras opacas para cubrir contraseñas visibles y enmascaradas, nombres personales y SSID privados. Conservan el nombre público del portal, la dirección local, los controles y los mensajes técnicos.

## Resultados por caso

| Caso | Captura | Resultado observado | Estado |
| --- | --- | --- | --- |
| 1. Apertura del portal | [01 · Portal cautivo](01-portal-cautivo.png) | El iPhone muestra WiFiManager en `192.168.4.1` al acceder a `SmartPark-Config`. | **APROBADO** |
| 2. Selección y guardado | [02 · Redes y formulario](02-redes-y-configuracion-wifi.png), [03 · Primer intento](03-intento-conexion.png), [04 · Segunda red](04-configuracion-segunda-red.png), [05 · Segundo intento](05-intento-segunda-red.png) | El formulario muestra la selección de red. Los mensajes de guardado acreditan el envío y el intento de conexión. Falta confirmar que el ESP32 obtuvo IP y guardó el perfil. | **PARCIAL** |
| 3. Credenciales incorrectas | [04 · Segunda red](04-configuracion-segunda-red.png), [05 · Segundo intento](05-intento-segunda-red.png), [06 · Reintento](06-reintento-segunda-red.png) | Se observa el intento, el retorno al formulario y el estado **Not connected**. Falta verificar que la causa fue una clave incorrecta y que el ESP32 conservó el perfil anterior. | **PARCIAL** |
| 4. Persistencia y reapertura | [07 · Redes guardadas del iPhone](07-redes-guardadas.png) | `SmartPark-Config` figura en el teléfono. Falta evidencia de reconexión automática del ESP32 tras reiniciar y de reapertura mediante `WIFI_CONFIG`. | **PENDIENTE** |

El acceso al portal está demostrado. **Saving Credentials** indica que comenzó un intento de conexión.

### Evidencia complementaria del monitor Serial

La captura del 9 de diciembre de 2026 muestra `AWS WiFi=conectado MQTT/TLS=conectado`, `reconexiones=2` y el contador `accepted=5` del Shadow. Esto acredita conectividad con AWS y respuestas aceptadas del Shadow durante la sesión capturada. También se observan lecturas de 8,5 cm del HC‑SR04 en modo automático. La captura no identifica el perfil Wi‑Fi en uso ni vincula la conexión con un intento concreto del portal o con un reinicio del ESP32. No se pudo adjuntar el PNG desde la ruta temporal de macOS. Estos datos se transcribieron de la captura adjunta.

## Validaciones pendientes

Captura el monitor con `pio device monitor -b 115200 -f time` y revisa el contenido antes de archivarlo como `serial.txt`.

1. **Conexión válida y AWS.** Configura una red de 2,4 GHz. Registra `WIFI_STATUS` con conexión activa, portal inactivo e IP asignada. Busca `AWS MQTT/TLS conectado` y confirma que se actualiza el estado `reported` del Device Shadow.
2. **Clave incorrecta y recuperación.** Tras validar la red, abre el portal con `WIFI_CONFIG`, envía deliberadamente una clave incorrecta y registra el resultado. Cierra el portal y vuelve a consultar `WIFI_STATUS` después de que el ESP32 reintente el perfil anterior. Confirma que recupera conexión en la red anterior.
3. **Persistencia.** Reinicia el ESP32 sin ejecutar `WIFI_RESET CONFIRM`. Registra que el ESP32 obtiene IP con la red guardada y que el portal queda inactivo. Comprueba la reconexión a AWS.
4. **Reapertura.** Con el ESP32 conectado, envía `WIFI_CONFIG` y registra `WiFi: portal SmartPark-Config activo`. Captura el acceso desde el iPhone sin reprogramar.
