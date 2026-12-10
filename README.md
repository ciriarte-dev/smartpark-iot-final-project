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

- **Informe técnico del Proyecto Final:** [docs/informe-proyecto-final.md](docs/informe-proyecto-final.md).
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

Pines, adaptación de niveles y alimentación: [sección 2.3 del informe](docs/informe-proyecto-final.md#23-diagrama-de-circuito) y [`include/config.example.h`](include/config.example.h). La justificación de cada componente y de usar un solo objeto inteligente está en la [sección 1.2 del informe](docs/informe-proyecto-final.md#12-justificación-de-los-objetos-sensores-y-actuadores).

## Arquitectura

![Arquitectura del Proyecto Final](docs/diagrams/proyecto-final/02-arquitectura.png)

Fuente: [`02-arquitectura.html`](docs/diagrams/proyecto-final/02-arquitectura.html). El sistema tiene tres flujos:

- **Control:** Alexa → `SmartParkAlexaBackend` → Device Shadow → ESP32. La skill solo escribe en `desired`; el ESP32 aplica la orden con las reglas del Edge y confirma en `reported`.
- **Histórico:** ESP32 → `smartpark/<thingName>/history/v1` → regla `SmartParkHistoryIngest` → `SmartParkHistoryProcessor` → tabla `SmartParkHistory`.
- **Reportes (solo lectura):** `SmartParkHistory` → [`export_history.py`](reports/powerbi/export_history.py) → CSV → Power BI Desktop. El script lee la tabla con un perfil AWS que solo tiene `dynamodb:DescribeTable` y `dynamodb:Query` (`--profile`), o procesa una exportación CSV de la consola de DynamoDB (`--evidence`); la entrega usó la segunda. Nunca escribe en las tablas ni en el Shadow.

Los flujos de control e histórico solo se encuentran en AWS IoT Core; el de reportes sale de AWS. Descripción completa en la [sección 2.2 del informe](docs/informe-proyecto-final.md#22-diagrama-de-arquitectura).

## Diagramas

Diagramas principales del Proyecto Final. La lista completa, con los diagramas de la Práctica 4 que no cambiaron, está en la [sección 9.5 del informe](docs/informe-proyecto-final.md#95-diagramas).

| Diagrama | Imagen | Sección del informe |
|---|---|---|
| Bloques | [01-bloques](docs/diagrams/proyecto-final/01-bloques.png) | [2.1](docs/informe-proyecto-final.md#21-diagrama-de-bloques) |
| Clases del firmware | [04-clases-firmware](docs/diagrams/proyecto-final/04-clases-firmware.png) | [2.4](docs/informe-proyecto-final.md#24-diagramas-de-clases) |
| Clases de las Lambdas | [05-clases-lambdas](docs/diagrams/proyecto-final/05-clases-lambdas.png) | [2.4](docs/informe-proyecto-final.md#24-diagramas-de-clases) |
| Orden de barrera por voz y respuesta del cierre | [07-secuencia-comando](docs/diagrams/proyecto-final/07-secuencia-comando.png) | [2.5](docs/informe-proyecto-final.md#25-diagramas-de-secuencia) |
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
- Skill de Alexa con vinculación por PIN temporal, consultas de sensores y plazas, control de la barrera y cambio de modo y antirrebote por voz. Tras un cierre, la skill lee el resultado en el Shadow y explica si quedó bloqueado.
- Reporte en Power BI con filtros por Thing y por rango de fechas (RF17), alimentado por una exportación de solo lectura de `SmartParkHistory` o por un CSV de la consola de DynamoDB (RF18).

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

El plan del Proyecto Final ([sección 4.1 del informe](docs/informe-proyecto-final.md#41-plan-de-pruebas)) conserva seis pruebas de la Práctica 4 que cumplieron y prueban componentes sin cambios, y agrega ocho pruebas para lo nuevo. La evidencia de cada prueba nueva está en `docs/evidencias/proyecto-final/<ID>/`.

### Pruebas nuevas del Proyecto Final

| ID | Prueba | Requisitos | Criterio | Resultado | Estado | Evidencia |
|---|---|---|---|---|---|---|
| PF-05 | Portal cautivo: configuración, clave incorrecta, persistencia y reapertura con `WIFI_CONFIG` | RF16 | Solo se guarda la red válida; la reapertura no exige reprogramar | Portal abierto desde un iPhone y formulario enviado; los otros casos sin evidencia | ⚠️ Parcial | [PF-05](docs/evidencias/proyecto-final/PF-05/) |
| PF-06 | Apertura y cierre automáticos; parqueo lleno | RF13 (E2, E5, E6) | Abre solo con plaza libre; cierra al liberarse la entrada | 3 ciclos completos; caso lleno no grabado | ⚠️ Parcial | [PF-06](docs/evidencias/proyecto-final/PF-06/) |
| PF-07 | *"cierra la barrera"* con la entrada ocupada y libre | RF13 (E3) | Bloquea con la entrada ocupada; cierra con la entrada libre | 3 cierres sin ejecutar con el carrito; 0 de 3 con la entrada libre | ⚠️ Parcial | [PF-07](docs/evidencias/proyecto-final/PF-07/) |
| PF-08 | Reporte con datos reales, filtros e indicadores; escritura con el perfil | RF17, RF18 | Datos nuevos, filtros y perfil sin escritura | 1003 eventos en las 6 páginas con filtros; escritura no probada | ✅ RF17 · ⬜ escritura | [PF-08](docs/evidencias/proyecto-final/PF-08/) |
| PNF-03 | Tiempo desde "Guardar" hasta `AWS MQTT/TLS conectado` | RNF13 | máx ≤ 60 s (10 rep.) | Sin datos | ⬜ No verificado | [PNF-03](docs/evidencias/proyecto-final/PNF-03/) |
| PNF-04 | Respuesta de la apertura y del cierre automáticos | RNF9 (E5, E6) | Apertura ≤ 2,7 s; cierre ≤ 1,2 s (10 + 10) | Apertura 1,43 / 1,83 s; cierre 0,98 / 1,17 s (media / máx, n = 3) | ⚠️ n = 3 | [PNF-04](docs/evidencias/proyecto-final/PNF-04/) |
| PNF-05 | 30 min de uso; integridad por `eventId` | RNF1, RNF7 | 0 reinicios; integridad ≥ 99 % | Sin sesión de 30 min; integridad por `bootId`/`seq` sobre la exportación: 53,5 % | RNF1 ⬜ · RNF7 ❌ | [PNF-05](docs/evidencias/proyecto-final/PNF-05/) |
| PNF-06 | Desde el `receivedAt` del último evento hasta verlo en Power BI | RNF14 | máx ≤ 5 min (10 rep.) | 1 observación: ≈ 10 h hasta la exportación | ⬜ No verificado | [PNF-06](docs/evidencias/proyecto-final/PNF-06/) |

Condiciones: cada tiempo se mide al menos 10 veces, con media y máximo, en décimas de segundo; todo sobre el objeto físico; integridad por `eventId` (`bootId-seq`); evidencias en `docs/evidencias/proyecto-final/<ID>/`. El ESP32 se reinicia antes de PNF-05, porque la conexión con AWS se corta a los 60 min conectados.

Resultados en la [sección 4 del informe](docs/informe-proyecto-final.md#4-pruebas-y-validaciones) y estado de cada requerimiento en la [matriz de cumplimiento (5.1)](docs/informe-proyecto-final.md#51-matriz-de-cumplimiento).

### Pruebas heredadas de la Práctica 4

Ejecutadas en la sesión del 22-Nov-2026. El resultado es el que declara el informe entregado de la P4 ([matriz de cumplimiento](https://github.com/ciriarte-dev/smartpark-iot-practice-4-aws-alexa/blob/49b544f/docs/informe-practica-4.md#51-matriz-de-cumplimiento)); el detalle está en las [secciones 4.2 y 4.3 del informe](docs/informe-proyecto-final.md#42-pruebas-funcionales). La copia de [`docs/informe-practica-4.md`](docs/informe-practica-4.md) en este repositorio es anterior a esa sesión.

| ID | ID en la P4 | Qué verificó | Requisitos | Resultado declarado en la P4 | Evidencia |
|---|---|---|---|---|---|
| PF-01 | PF-01 | `DISTANCE` a 10/20/30 cm y `SLOT1`; cambio de la plaza en `reported` | RF1, RF2 | ✅ Error máx 0,5 cm; detección 30/30 | [`pf01.md`](docs/evidencias/pruebas/PF-01/pf01.md), [`pf01-sesion.mp4`](docs/evidencias/pruebas/PF-01/pf01-sesion.mp4) |
| PF-02 | PF-02 | Abrir y cerrar por voz contrastando `desired`; consultas de distancia, vehículo y barrera | RF3–RF6 | ✅ 6/6 órdenes; 46/48 lecturas (2 dentro de la histéresis) | [`pf02.md`](docs/evidencias/pruebas/PF-02/pf02.md), [`Abrir-Cerrar.mp4`](docs/evidencias/pruebas/PF-02/Abrir-Cerrar.mp4) |
| PF-03 | PF-04 | `OPEN`/`CLOSE` por Serial y voz; exportación de `SmartParkHistory` con los 9 atributos | RF10, RF12 | ✅ RF10 y RF12 (86 ítems únicos) | [`historial-barrera.csv`](docs/evidencias/pruebas/PF-04/historial-barrera.csv), [`historial-muestra.csv`](docs/evidencias/pruebas/PF-04/historial-muestra.csv) |
| PF-04 | PF-07 | Plazas, plaza 2, modo y antirrebote por voz; 200 y 120 ms; 1001 ms rechazado sin escribir el Shadow; ayuda, cancelar, detener | RF14, RF3 | ✅ Cumple | [`PF-07/README.md`](docs/evidencias/pruebas/PF-07/README.md) |
| PNF-01 | PNF-02 | Exactitud del HC-SR04 a 10, 20 y 30 cm | RNF2 | ✅ Error máx 1,0 cm (≤ 1 cm) | [`registro-no-funcionales.md`](docs/evidencias/pruebas/PNF-01/registro-no-funcionales.md) |
| PNF-02 | PNF-04 | IR → LED medido cuadro a cuadro | RNF9 (E1) | ✅ Máx 0,167 s (0,300 s con el criterio más conservador) | [`mediciones.csv`](docs/evidencias/pruebas/PNF-04/mediciones.csv), [`PNF-04/cuadros/`](docs/evidencias/pruebas/PNF-04/cuadros/) |

En PF-02, el cierre por voz ahora depende de E3: el resultado heredado vale para la apertura y las consultas, y el cierre se prueba en PF-07.

### Pruebas automáticas

Ejecutadas el 2026-12-10 sobre el commit `a9411` (igual a `main`), sin cambios locales en el código ([sección 4.5 del informe](docs/informe-proyecto-final.md#45-pruebas-automáticas)).

| ID | Suite | Resultado | Salida |
|---|---|---|---|
| PA-01 | Compilación del firmware (`pio run`) | SUCCESS · RAM 15,6 % · Flash 77,3 % | [`pio-run.txt`](docs/evidencias/proyecto-final/pruebas-automaticas/pio-run.txt) |
| PA-02 | Firmware con dobles y contrato del histórico | 9/9 suites PASS; 14 cargas del firmware aceptadas por la Lambda | [`host-tests.txt`](docs/evidencias/proyecto-final/pruebas-automaticas/host-tests.txt) |
| PA-03 | Lambdas y exportador de reportes | Lambdas 115/115 OK · exportador 9/9 OK (en Windows, con `tzdata` instalado) | [`lambda-unittest.txt`](docs/evidencias/proyecto-final/pruebas-automaticas/lambda-unittest.txt), [`powerbi-unittest.txt`](docs/evidencias/proyecto-final/pruebas-automaticas/powerbi-unittest.txt) |

Las salidas de la Práctica 4 (2026-11-23, commit `ad5d377`) quedan como antecedente en [`docs/evidencias/pruebas-automaticas/`](docs/evidencias/pruebas-automaticas/).

## Reportes

El reporte está hecho en Power BI Desktop: [`SmartPark_Reportes.pbix`](reports/powerbi/SmartPark_Reportes.pbix) y su exportación en [PDF](reports/powerbi/SmartPark_Reportes.pdf). El modelo, las medidas DAX, las transformaciones de Power Query y el tema están en [`reports/powerbi/`](reports/powerbi/), con el detalle de las tablas en [`modelo-y-tablas-powerbi.md`](reports/powerbi/modelo-y-tablas-powerbi.md) y de los campos en [`diccionario.md`](reports/powerbi/diccionario.md).

Capturas de las 6 páginas, exportadas del PDF: [resumen](docs/evidencias/proyecto-final/reportes/pagina-1.png) · [ocupación](docs/evidencias/proyecto-final/reportes/pagina-2.png) · [barrera por origen](docs/evidencias/proyecto-final/reportes/pagina-3.png) · [saturación](docs/evidencias/proyecto-final/reportes/pagina-4.png) · [permanencia](docs/evidencias/proyecto-final/reportes/pagina-5.png) · [calidad de datos](docs/evidencias/proyecto-final/reportes/pagina-6.png). Muestran **1003 eventos** reales de `smartpark-grupo9-01`, del **19 de noviembre al 9 de diciembre de 2026**: 87 muestras, 678 transiciones de plaza, 98 aperturas y 94 cierres. Los datos vienen de `results-3.csv`, exportado desde la consola de DynamoDB y procesado con `export_history.py --evidence`. Indicadores y decisiones: [sección 5.4 del informe](docs/informe-proyecto-final.md#54-indicadores-obtenidos-en-los-reportes).

Para actualizar los datos, exporta `SmartParkHistory` con un perfil AWS de solo lectura (`dynamodb:DescribeTable` y `dynamodb:Query` sobre la tabla) y luego pulsa **Actualizar** en Power BI:

```sh
python -m pip install -r reports/powerbi/requirements.txt
python reports/powerbi/export_history.py --profile <perfil-solo-lectura> --thing smartpark-grupo9-01 --from '<inicio ISO 8601>' --to '<fin ISO 8601>'
```

El script usa `Query` por Thing y rango de fechas; `Scan` solo se usa si se pasa `--allow-scan`. Los CSV se escriben en `reports/powerbi/data/`, que no se versiona. Pasos de importación en Power BI: [reports/powerbi/README.md](reports/powerbi/README.md#importar-y-actualizar-en-power-bi-desktop).

Para reprocesar una exportación CSV de la consola, usa `--evidence <archivo.csv>` en lugar de `--profile` ([reports/powerbi/README.md](reports/powerbi/README.md#actualizar-desde-el-csv-de-la-consola)).

Frecuencia de actualización: una exportación diaria y otra antes de cada demostración (RNF14, [sección 1.4 del informe](docs/informe-proyecto-final.md#14-requerimientos-no-funcionales)).

## Ejemplos de frases de Alexa

Invocación: **"Alexa, abre parqueo inteligente"**. Frases copiadas tal cual de [`alexa/es-US.smartpark-v2.final.json`](alexa/es-US.smartpark-v2.final.json):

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

Intents, slots y respuestas: [sección 2.12 del informe](docs/informe-proyecto-final.md#212-diseño-de-la-skill-de-alexa).
