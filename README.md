# Proyecto Final — Sistema IoT con AWS, Alexa y Reportes para la Toma de Decisiones

**SmartPark — Diseño, construcción e integración de un Sistema IoT completo: objeto inteligente configurable mediante portal cautivo, AWS (IoT Core, IoT Rules, Lambda y DynamoDB), Alexa y reportes implementados para la toma de decisiones**

**Asignatura:** Internet de las Cosas [SIS-234]

**Semestre:** 2-2026

**Grupo:** 9

**Integrantes:**

- Carlos Eduardo Iriarte Rodríguez
- Isabella Catherine Montes Iñiguez
- Henry Alejandro Rivera Mendez

---

## Documentación

- **Informe técnico del Proyecto Final:** [docs/informe-proyecto-final.md](docs/informe-proyecto-final.md). Verificación punto por punto contra el enunciado: [anexo 9.7](docs/informe-proyecto-final.md#97-verificación-contra-el-enunciado).
- Configuración de red con portal cautivo (RF16): [docs/rf16-wifimanager.md](docs/rf16-wifimanager.md)
- Reportes en Power BI y exportación de datos (RF17, RF18): [reports/powerbi/README.md](reports/powerbi/README.md)
- Firmware V2 (plazas, circuito, control local y Shadow): [docs/firmware-v2.md](docs/firmware-v2.md)
- Histórico en AWS (regla de IoT, Lambda y DynamoDB): [docs/historial-aws-practica-4.md](docs/historial-aws-practica-4.md)
- Skill de Alexa (intents y despliegue): [docs/alexa-practica-4.md](docs/alexa-practica-4.md)

Antecedentes: el Proyecto Final extiende la Práctica 4 ([informe entregado de la Práctica 4](https://github.com/ciriarte-dev/smartpark-iot-practice-4-aws-alexa/blob/49b544f/docs/informe-practica-4.md) (commit `49b544f`), [copia local, anterior a la sesión de pruebas](docs/informe-practica-4.md), [repositorio de la Práctica 4](https://github.com/ciriarte-dev/smartpark-iot-practice-4-aws-alexa)), que a su vez extiende la Práctica 3 ([repositorio de la Práctica 3](https://github.com/HenryRiveraM/smartpark-practica-3)).

---

## Descripción del proyecto

SmartPark controla un parqueo de cuatro plazas con barrera de entrada. El objeto inteligente (Thing `smartpark-grupo9-01`, ESP32) detecta la ocupación de cada plaza, muestra la disponibilidad en LEDs y en una LCD y mueve la barrera. La red WiFi se configura desde el celular con un portal cautivo (WiFiManager), sin recompilar el firmware. En modo `automatico`, el Edge abre la barrera cuando el HC-SR04 confirma un vehículo en la entrada y hay una plaza libre, la cierra cuando la entrada queda despejada y bloquea la apertura si el parqueo está lleno. El estado se sincroniza con el Device Shadow de AWS IoT Core, cada evento se guarda en DynamoDB a través de una regla de IoT y una Lambda, y una skill de Alexa consulta y controla el parqueo escribiendo solo en `desired`. Los datos guardados se exportan a un reporte de Power BI.

Caso de uso, actores y ampliación respecto a la Práctica 4: [sección 1.1 del informe](docs/informe-proyecto-final.md#11-caso-de-uso-final-y-ampliación-respecto-a-la-práctica-4).

## Hardware utilizado

| Componente | Cantidad | Uso |
|---|---|---|
| ESP32 DOIT DevKit V1 | 1 | Controlador del objeto inteligente |
| Sensor IR de reflexión (salida digital) | 4 | Ocupación de cada plaza |
| Sensor ultrasónico HC-SR04 | 1 | Distancia y presencia de un vehículo en la entrada; decide la apertura y el cierre automáticos |
| Servo SG90 | 1 | Barrera (0° cerrada, 90° abierta) |
| LED rojo y LED verde | 8 (2 por plaza) | Indicación local de ocupación |
| LCD 16×2 con adaptador I²C PCF8574 | 1 | Resumen de ocupación, modo, barrera y bloqueo |

Pines, adaptación de niveles y alimentación: [sección 2.3 del informe de la Práctica 4](docs/informe-practica-4.md#23-diagrama-de-circuito) y [`include/config.example.h`](include/config.example.h). La justificación de cada componente y de usar un solo objeto inteligente está en la [sección 1.2 del informe](docs/informe-proyecto-final.md#12-justificación-de-los-objetos-sensores-y-actuadores).

## Arquitectura

![Arquitectura del Proyecto Final](docs/diagrams/proyecto-final/02-arquitectura.png)

Fuente: [`02-arquitectura.html`](docs/diagrams/proyecto-final/02-arquitectura.html). El sistema tiene tres flujos:

- **Control:** Alexa → `SmartParkAlexaBackend` → Device Shadow → ESP32. La skill solo escribe en `desired`; el ESP32 aplica la orden con las reglas del Edge y confirma en `reported`.
- **Histórico:** ESP32 → `smartpark/<thingName>/history/v1` → regla `SmartParkHistoryIngest` → `SmartParkHistoryProcessor` → tabla `SmartParkHistory`.
- **Reportes (solo lectura):** `SmartParkHistory` → [`export_history.py`](reports/powerbi/export_history.py) → CSV → Power BI Desktop. El script usa un perfil AWS con `dynamodb:DescribeTable` y `dynamodb:Query` y nunca escribe en las tablas ni en el Shadow.

Los flujos de control e histórico solo se encuentran en AWS IoT Core; el de reportes sale de AWS. Descripción completa en la [sección 2.2 del informe](docs/informe-proyecto-final.md#22-diagrama-de-arquitectura).

## Diagramas

Diagramas principales del Proyecto Final. La lista completa, con los diagramas de la Práctica 4 que no cambiaron, está en la [sección 9.5 del informe](docs/informe-proyecto-final.md#95-diagramas).

| Diagrama | Imagen | Sección del informe |
|---|---|---|
| Bloques | [01-bloques](docs/diagrams/proyecto-final/01-bloques.png) | [2.1](docs/informe-proyecto-final.md#21-diagrama-de-bloques) |
| Clases del firmware | [04-clases-firmware](docs/diagrams/proyecto-final/04-clases-firmware.png) | [2.4](docs/informe-proyecto-final.md#24-diagramas-de-clases) |
| Arranque y configuración de la red WiFi | [14a-arranque-wifi](docs/diagrams/proyecto-final/14a-arranque-wifi.png) | [2.7](docs/informe-proyecto-final.md#27-arranque-y-configuración-de-red) |
| Sesión AWS | [14b-sesion-aws](docs/diagrams/proyecto-final/14b-sesion-aws.png) | [2.7](docs/informe-proyecto-final.md#27-arranque-y-configuración-de-red) |
| Estados del modo de control y de la barrera automática | [11-estados-control](docs/diagrams/proyecto-final/11-estados-control.png) · [11b-estados-barrera](docs/diagrams/proyecto-final/11b-estados-barrera.png) | [2.6](docs/informe-proyecto-final.md#26-lógica-de-control-edge--nube) |
| Apertura y cierre automáticos en el Edge (E5, E6) | [15-secuencia-edge-automatica](docs/diagrams/proyecto-final/15-secuencia-edge-automatica.png) | [2.5](docs/informe-proyecto-final.md#25-diagramas-de-secuencia) |
| Flujo de datos hacia los reportes | [16-flujo-reportes](docs/diagrams/proyecto-final/16-flujo-reportes.png) | [2.13](docs/informe-proyecto-final.md#213-diseño-de-reportes-y-dashboards) |
| Configuración de red por portal cautivo (secuencia) | [17-secuencia-portal](docs/diagrams/proyecto-final/17-secuencia-portal.png) | [2.7](docs/informe-proyecto-final.md#27-arranque-y-configuración-de-red) |
| Vinculación usuario ↔ *Thing* con PIN | [18-secuencia-vinculacion](docs/diagrams/proyecto-final/18-secuencia-vinculacion.png) | [2.5](docs/informe-proyecto-final.md#25-diagramas-de-secuencia) |

## Funcionalidades principales

- Configuración de la red WiFi con un portal cautivo (`SmartPark-Config`), perfil guardado en NVS y reapertura del portal por Serial sin reprogramar (RF16).
- Detección de la ocupación por plaza con antirrebote configurable (50–1000 ms) y medición de distancia en la entrada.
- Indicación local con LEDs y LCD, también sin conexión.
- Modos `manual` y `automatico`. En `automatico`, el Edge bloquea la apertura cuando no quedan plazas libres (E2), abre la barrera al confirmar un vehículo en la entrada (E5) y la cierra cuando la entrada queda despejada (E6).
- Un cierre por voz o por Serial solo se ejecuta si el HC-SR04 confirma la entrada libre (E3, modificada respecto a la Práctica 4). Una orden remota de más de 30 s no mueve la barrera (E4).
- Sincronización con el Device Shadow: reporte por evento y respaldo cada 30 s; aplicación de `desired` (barrera, modo y antirrebote).
- Histórico de lecturas y cambios de barrera validado por una Lambda y guardado en DynamoDB; los mensajes inválidos se descartan.
- Skill de Alexa con vinculación por PIN temporal, consultas de sensores y plazas, control de la barrera y cambio de modo y antirrebote por voz.
- Reporte en Power BI con filtros por Thing y por rango de fechas (RF17), alimentado por una exportación de solo lectura de `SmartParkHistory` (RF18).

Requerimientos completos, reglas E1–E6 y trazabilidad: [secciones 1.3 a 1.5 del informe](docs/informe-proyecto-final.md#13-requerimientos-funcionales). Diagrama de arranque y configuración de red: [sección 2.7](docs/informe-proyecto-final.md#27-arranque-y-configuración-de-red).

## Tecnologías

- **Firmware:** C++ con Arduino sobre PlatformIO (`espressif32@7.1.0`, placa `esp32doit-devkit-v1`), FreeRTOS, ESP32Servo 1.1.2, PubSubClient 2.8, ArduinoJson 6.21.5 y WiFiManager (commit `d82d0a1`) ([`platformio.ini`](platformio.ini)).
- **AWS:** IoT Core (Device Shadow, MQTT sobre TLS con certificados X.509, IoT Rules), Lambda con Python 3.13 y DynamoDB.
- **Alexa:** Alexa Skills Kit con ASK SDK para Python, idioma `es-US`.
- **Reportes:** Power BI Desktop con Power Query y DAX; exportación con Python 3.9 o superior y boto3 ([`reports/powerbi/requirements.txt`](reports/powerbi/requirements.txt)).

## Configuración

Los archivos con valores reales no se versionan: `include/config.h` e `include/secrets.h` están excluidos en [`.gitignore`](.gitignore). Se crean a partir de las plantillas:

```sh
cp include/config.example.h include/config.h
cp include/secrets.example.h include/secrets.h
```

- En `include/config.h`: `AWS_IOT_ENDPOINT` (endpoint de datos del dispositivo de la cuenta), `THING_NAME` y, si hace falta, pines, `PARKING_CAPACITY` y tiempos.
- En `include/secrets.h`: `WIFI_CONFIG_AP_PASSWORD` (clave del portal, de 8 a 63 caracteres) y los tres PEM (Amazon Root CA 1, certificado del dispositivo y clave privada). Sin una clave válida el portal no se abre.

Primera configuración de red: al encender sin una red guardada, el ESP32 abre el punto de acceso `SmartPark-Config`. Desde el celular, conéctate a ese punto de acceso con la clave de `WIFI_CONFIG_AP_PASSWORD`; si el aviso del portal no aparece, abre `http://192.168.4.1/`. Elige una red de 2,4 GHz e ingresa su contraseña. El ESP32 guarda la red solo si logra conectarse y la recuerda tras reiniciar. Si la red guardada falla, el portal se vuelve a ofrecer. Detalles y pasos de validación: [docs/rf16-wifimanager.md](docs/rf16-wifimanager.md).

Recursos de AWS, plantillas de políticas y permisos: [sección 3.3 del informe](docs/informe-proyecto-final.md#33-configuraciones-de-aws-y-permisos). Configuración de la skill: [sección 3.4 del informe](docs/informe-proyecto-final.md#34-configuraciones-de-alexa).

## Compilar, cargar y probar

Firmware:

```sh
pio run                 # compilar
pio run -t upload       # cargar en el ESP32
pio device monitor      # monitor serie a 115200 baudios
```

En el monitor serie se aceptan los comandos `OPEN`, `CLOSE`, `STATUS`, `DISTANCE`, `SLOT1`, `LCDRESET` (reinicializa la LCD sin mover el servo), `WIFI_CONFIG` (reabre el portal), `WIFI_STATUS` (conexión, IP y estado del portal), `WIFI_RESET CONFIRM` (borra la red guardada y reabre el portal) y `HELP` ([`include/SerialCommands.h`](include/SerialCommands.h)). Para aislar una falla de la pantalla existe el entorno de diagnóstico `pio run -e lcd-diagnostico -t upload` ([`src/lcd_diagnostico.cpp`](src/lcd_diagnostico.cpp)); `pio run` solo compila el firmware principal.

Pruebas automáticas:

```sh
sh test/run_host_tests.sh    # firmware con dobles en el host

cd lambda
AWS_EC2_METADATA_DISABLED=true python -m unittest discover -s tests    # Lambdas

cd ..
python -m unittest discover -s reports/powerbi -v    # exportación de reportes
```

En Windows, las pruebas de las Lambdas necesitan `PYTHONUTF8=1` para leer el modelo de Alexa. Empaquetado de las Lambdas: `sh scripts/build.sh` desde `lambda/` ([`lambda/README.md`](lambda/README.md)).

Plan de pruebas, resultados y salidas guardadas: sección [Pruebas](#pruebas).

## Pruebas

### Plan del Proyecto Final

Las pruebas en vivo se hacen en una sesión de cuatro bloques ([sección 4.1 del informe](docs/informe-proyecto-final.md#41-plan-de-pruebas-y-hojas-de-registro)). Cada bloque tiene su hoja de registro, y la [checklist](docs/evidencias/hojas-registro/checklist-sesion-pruebas.md) reúne la preparación, el orden y los avisos de la sesión.

| Bloque | Pruebas | Qué verifica | Hoja |
|---|---|---|---|
| 1 · Ventana de 30 min sin cortes | PF-01 a PF-04, PNF-01 | Skill y vinculación (RF4–RF9, RF14); barrera por voz y tiempo de respuesta (RF3, RF5, RF6, RF12, RNF4); reglas E1–E6 (RF13, RNF3, RNF9); almacenamiento, latencia e integridad por `eventId` (RF10–RF12, RNF5, RNF7, RNF8); estabilidad y exactitud del HC-SR04 (RNF1, RNF2) | [bloque 1](docs/evidencias/hojas-registro/bloque-1-ventana-30min.md) |
| 2 · Portal | PF-05 | Configuración de red con el portal cautivo: 10 configuraciones, clave incorrecta, red ausente, persistencia tras reiniciar, reapertura y borrado (RF16, RNF13) | [bloque 2](docs/evidencias/hojas-registro/bloque-2-portal.md) |
| 3 · Cortes de red | PF-06 | 10 cortes de 45 s: reconexión, `desired` aplicado al volver, E5 y E6 sin red, cola del histórico y orden vencida (E4) (RF3, RF13, RNF6, RNF10) | [bloque 3](docs/evidencias/hojas-registro/bloque-3-cortes.md) |
| 4 · Reportes | PF-07 | 10 ciclos de exportar y **Actualizar** en Power BI; filtros por Thing y fechas; orígenes de las aperturas; permiso de solo lectura (RF17, RF18, RNF14) | [bloque 4](docs/evidencias/hojas-registro/bloque-4-reportes.md) |

Condiciones de la sesión:

- Cada tiempo se mide al menos 10 veces y se informa con media y máximo, en décimas de segundo (video de ≥ 30 fps con el reloj del PC en cuadro, o log serie con hora).
- Todo se mide sobre el objeto físico.
- La integridad del almacenamiento se comprueba por `eventId` (`bootId-seq`): cada evento publicado debe estar en `SmartParkHistory`.
- Logs, exportaciones, videos y capturas se suben al repositorio, en `docs/evidencias/proyecto-final/`.

Los resultados se registran en la [sección 4 del informe](docs/informe-proyecto-final.md#4-pruebas-y-validaciones) y el estado de cada requerimiento en la [matriz de cumplimiento (5.1)](docs/informe-proyecto-final.md#51-matriz-de-cumplimiento).

### Pruebas automáticas del Proyecto Final

Ejecutadas el 2026-12-08 sobre el commit `1cdce`, sin cambios locales en el código ([sección 4.5 del informe](docs/informe-proyecto-final.md#45-pruebas-automáticas)). Si el código cambia antes de la entrega, se vuelven a ejecutar.

| ID | Suite | Resultado | Salida |
|---|---|---|---|
| PA-01 | Compilación del firmware (`pio run`) | SUCCESS · RAM 15,6 % · Flash 77,3 % | [`pio-run.txt`](docs/evidencias/proyecto-final/pruebas-automaticas/pio-run.txt) |
| PA-02 | Firmware con dobles y contrato del histórico | 9/9 suites PASS; 14 cargas del firmware aceptadas por la Lambda | [`host-tests.txt`](docs/evidencias/proyecto-final/pruebas-automaticas/host-tests.txt) |
| PA-03 | Lambdas y exportador de reportes | Lambdas 108/108 OK · exportador 8/8 OK (en Windows, con `tzdata` instalado) | [`lambda-unittest.txt`](docs/evidencias/proyecto-final/pruebas-automaticas/lambda-unittest.txt), [`powerbi-unittest.txt`](docs/evidencias/proyecto-final/pruebas-automaticas/powerbi-unittest.txt) |

### Pruebas de la Práctica 4 (antecedentes)

Estas pruebas son de la Práctica 4: sesión en vivo del 22/11/2026 y pruebas automáticas del 23/11/2026. Usan la numeración de la P4, que no coincide con la del Proyecto Final; las pruebas del Proyecto Final están en la [sección 4 del informe](docs/informe-proyecto-final.md#4-pruebas-y-validaciones). El resultado es el que declara el informe entregado de la P4 ([matriz de cumplimiento en su repositorio](https://github.com/ciriarte-dev/smartpark-iot-practice-4-aws-alexa/blob/49b544f/docs/informe-practica-4.md#51-matriz-de-cumplimiento)). La copia de [`docs/informe-practica-4.md`](docs/informe-practica-4.md) en este repositorio es anterior a esa sesión: sus tablas de resultados dicen "Pendiente de ejecución".

| ID (P4) | Qué verificó | Resultado declarado en la P4 | Evidencia |
|---|---|---|---|
| PF-02 | Apertura y cierre por voz (3 y 3) contrastados con `desired.barrera`; consultas de distancia, vehículo y estado de la barrera | ✅ Cumple: 6/6 órdenes dejaron `desired.barrera` en el valor pedido | [`Abrir-Cerrar.mp4`](docs/evidencias/pruebas/PF-02/Abrir-Cerrar.mp4), [`pf02.md`](docs/evidencias/pruebas/PF-02/pf02.md) |
| PNF-03 | Tiempo desde la orden por voz hasta el fin del movimiento del servo, con cronómetro (10 mediciones, RNF4) | ❌ No cumple: mín 1 s, promedio 1,9 s, máx 4 s; 9/10 ≤ 3,0 s; tiempos en segundos enteros | [`registro-no-funcionales.md`](docs/evidencias/pruebas/PNF-01/registro-no-funcionales.md) |
| PF-06 | Bloqueo de apertura (E2) con las 4 plazas ocupadas en `automatico` | ⚠️ Cumple parcial: LCD `APERTURA BLOQ.` con 0 libres y apertura aceptada con 1 libre; el rechazo de la orden no quedó filmado | [`PF-06/cuadros/`](docs/evidencias/pruebas/PF-06/cuadros/), [`Abrir.mp4`](docs/evidencias/pruebas/PF-06/Abrir.mp4) |
| PF-07 | Antirrebote por voz: consulta, ajuste a 200 y 120 ms y rechazo de 1001 ms sin escribir el Shadow; consultas de plazas y modo | ✅ Cumple | [`PF-07/README.md`](docs/evidencias/pruebas/PF-07/README.md), [`Antirrebote1001ms.mp4`](docs/evidencias/pruebas/PF-07/Antirrebote1001ms.mp4) |
| PNF-04 | Respuesta del Edge, IR → LED, medida cuadro a cuadro sobre el video de la sesión (RNF9) | ✅ Cumple: máx 0,167 s en 4 ocupaciones (criterio ≤ 0,3 s); con el criterio de inicio más conservador, 0,300 s, en el límite | [`mediciones.csv`](docs/evidencias/pruebas/PNF-04/mediciones.csv), [`PNF-04/cuadros/`](docs/evidencias/pruebas/PNF-04/cuadros/) |
| PNF-05 | Integridad del almacenamiento reconstruida con la secuencia del `eventId` (RNF7) | ❌ No cumple: M/N = 48/61 (78,7 %), criterio ≥ 99 % | [`historial-resultados.md`](docs/evidencias/analisis/historial-resultados.md#integridad-reconstruida-por-número-de-secuencia) |
| PA-01 | Compilación del firmware (`pio run`) | ✅ SUCCESS; RAM 15,2 %, Flash 73,7 % | [`pio-run.txt`](docs/evidencias/pruebas-automaticas/pio-run.txt) |
| PA-02 | Firmware con dobles en el host y contrato firmware → Lambda | ✅ 6/6 suites PASS; 12 cargas del firmware aceptadas por la Lambda | [`host-tests.txt`](docs/evidencias/pruebas-automaticas/host-tests.txt) |
| PA-03 | Lambdas (vinculación, skill, modelo de Alexa, sesión e histórico) | ✅ 108/108 OK | [`lambda-unittest.txt`](docs/evidencias/pruebas-automaticas/lambda-unittest.txt) |

Las salidas de [`docs/evidencias/pruebas-automaticas/`](docs/evidencias/pruebas-automaticas/) son de la Práctica 4 (2026-11-23, commit `b6f1c5e`) y quedan como antecedente; las del Proyecto Final están en [`docs/evidencias/proyecto-final/pruebas-automaticas/`](docs/evidencias/proyecto-final/pruebas-automaticas/).

## Reportes

El reporte está hecho en Power BI Desktop: [`SmartPark_Reportes.pbix`](reports/powerbi/SmartPark_Reportes.pbix) y su exportación en [PDF](reports/powerbi/SmartPark_Reportes.pdf). El modelo, las medidas DAX, las transformaciones de Power Query y el tema están en [`reports/powerbi/`](reports/powerbi/), con el detalle de las tablas en [`modelo-y-tablas-powerbi.md`](reports/powerbi/modelo-y-tablas-powerbi.md) y de los campos en [`diccionario.md`](reports/powerbi/diccionario.md).

Capturas de las 6 páginas, exportadas del PDF: [resumen](docs/evidencias/proyecto-final/reportes/pagina-1.png) · [ocupación](docs/evidencias/proyecto-final/reportes/pagina-2.png) · [barrera por origen](docs/evidencias/proyecto-final/reportes/pagina-3.png) · [saturación](docs/evidencias/proyecto-final/reportes/pagina-4.png) · [permanencia](docs/evidencias/proyecto-final/reportes/pagina-5.png) · [calidad de datos](docs/evidencias/proyecto-final/reportes/pagina-6.png). Por ahora muestran los datos de la Práctica 4 (84 eventos, 19 al 22 de noviembre).

Para actualizar los datos, exporta `SmartParkHistory` con un perfil AWS de solo lectura (`dynamodb:DescribeTable` y `dynamodb:Query` sobre la tabla) y luego pulsa **Actualizar** en Power BI:

```sh
python -m pip install -r reports/powerbi/requirements.txt
python reports/powerbi/export_history.py --profile <perfil-solo-lectura> --thing smartpark-grupo9-01 --from '<inicio ISO 8601>' --to '<fin ISO 8601>'
```

El script usa `Query` por Thing y rango de fechas; `Scan` solo se usa si se pasa `--allow-scan`. Los CSV se escriben en `reports/powerbi/data/`, que no se versiona. Pasos de importación en Power BI: [reports/powerbi/README.md](reports/powerbi/README.md#importar-y-actualizar-en-power-bi-desktop).

Frecuencia de actualización: ver RNF14 en la [sección 1.4 del informe](docs/informe-proyecto-final.md#14-requerimientos-no-funcionales). <!-- PENDIENTE: Isabella confirma la frecuencia real de actualización (el README de Power BI la llama "propuesta": diaria y antes de cada demostración). -->

<!-- PENDIENTE: el reporte versionado usa los 84 eventos de la Práctica 4 (19–22 nov). Cuando Isabella lo regenere con datos del Proyecto Final, indicar aquí el periodo de los datos. -->

## Ejemplos de frases de Alexa

Invocación: **"Alexa, abre parqueo inteligente"**. Frases tomadas de [`alexa/es-US.smartpark-v2.final.json`](alexa/es-US.smartpark-v2.final.json):

| Intent | Frase de ejemplo |
|---|---|
| `VincularParqueoIntent` | "vincula mi parqueo con el codigo {codigo}" |
| `CambiarVinculacionIntent` | "cambia mi vinculacion con el código {codigo}" |
| `ConsultarDisponiblesIntent` | "cuántos espacios hay disponibles" |
| `ConsultarOcupadosIntent` | "cuántas plazas están ocupadas" |
| `ConsultarEstacionamientoIntent` | "está libre la plaza {espacio}" |
| `ConsultarVehiculoIntent` | "hay un auto frente a la barrera" |
| `ConsultarDistanciaIntent` | "consulta la distancia" |
| `AbrirBarreraIntent` | "abrir" |
| `CerrarBarreraIntent` | "cerrar" |
| `EstadoBarreraIntent` | "consulta el estado de la barrera" · "consultar estado" |
| `ConsultarModoIntent` | "en qué modo está el parqueo" |
| `ActivarModoAutomaticoIntent` | "activa el modo automático" |
| `ActivarModoManualIntent` | "activa el modo manual" |
| `ConsultarAntirreboteIntent` | "consulta el antirrebote" |
| `CambiarAntirreboteIntent` | "ajusta el antirrebote a {milisegundos} milisegundos" |
| `DesvincularParqueoIntent` | "elimina la vinculación de mi parqueo inteligente" · "desvincula mi parqueo" |

Intents, slots y respuestas: [sección 2.11 del informe de la Práctica 4](docs/informe-practica-4.md#211-diseño-de-la-skill-de-alexa).
