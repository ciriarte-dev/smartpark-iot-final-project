# Proyecto Final — Sistema IoT con AWS, Alexa y Reportes para la Toma de Decisiones

**SmartPark — Objeto inteligente configurable mediante portal cautivo, integrado con AWS (IoT Core, IoT Rules, Lambda y DynamoDB), Alexa y reportes en Power BI para la toma de decisiones**

**Carrera:** Ingeniería de Sistemas

**Docente:** Eduardo Enrique Marin Garcia

**Asignatura:** Internet de las Cosas [SIS-234]

**Semestre:** 2-2026

**Grupo:** 9

**Integrantes:**

- Carlos Eduardo Iriarte Rodríguez
- Isabella Catherine Montes Iñiguez
- Henry Alejandro Rivera Mendez

**Repositorio:** <https://github.com/ciriarte-dev/smartpark-iot-final-project>

**Fecha de entrega:** 10-Dic-2026

**Commit evaluado:** último commit de `main` en la entrega (10-Dic-2026).

**Convención de estados:** ✅ Cumple · ⚠️ Cumple parcialmente · ❌ No cumple · 🔬 Verificado solo con prueba automática · ⬜ No verificado · — No aplica.

**Informe anterior:** [Práctica 4, informe entregado (`49b544f`)](https://github.com/ciriarte-dev/smartpark-iot-practice-4-aws-alexa/blob/49b544f/docs/informe-practica-4.md). La copia local [`informe-practica-4.md`](informe-practica-4.md) es anterior a su sesión de pruebas y no se modifica (9.2).

---

## Índice

1. [Caso de Uso y Requerimientos](#1-caso-de-uso-y-requerimientos)
2. [Análisis y Diseño](#2-análisis-y-diseño)
3. [Desarrollo e Implementación](#3-desarrollo-e-implementación)
4. [Pruebas y Validaciones](#4-pruebas-y-validaciones)
5. [Resultados](#5-resultados)
6. [Atención de observaciones de la Práctica 4 (RF19)](#6-atención-de-observaciones-de-la-práctica-4-rf19)
7. [Conclusiones](#7-conclusiones)
8. [Recomendaciones](#8-recomendaciones)
9. [Anexos](#9-anexos)

---

## 1. Caso de Uso y Requerimientos

### 1.1 Caso de uso final y ampliación respecto a la Práctica 4

**Problema.** Un parqueo pequeño de acceso controlado, con **cuatro plazas** y una barrera de entrada, necesita saber cuántas plazas quedan libres, no dejar entrar vehículos cuando está lleno y registrar cómo se usa para decidir horarios, tarifas o ampliaciones. Hoy eso lo resuelve un guardia a ojo.

**Base heredada.** En la P3, el objeto `smartpark-grupo9-01` (ESP32) medía la distancia con un HC-SR04 y movía un servo SG90 por voz a través del Device Shadow. En la P4 se agregaron 4 sensores IR (uno por plaza), LEDs, una LCD 16×2, los modos `manual` / `automatico`, el bloqueo de apertura en el Edge, el histórico en DynamoDB y 4 mockups de reportes ([informe de la P4, §1.1](informe-practica-4.md#11-caso-de-uso-y-ampliación-respecto-a-la-práctica-3)).

**Ampliación en el Proyecto Final.**

| Ámbito | Práctica 4 | Proyecto Final |
|---|---|---|
| Red WiFi | SSID y clave fijos en `secrets.h`; cambiar de red exigía recompilar | **Portal cautivo** con WiFiManager: AP `SmartPark-Config` con clave WPA2 y perfil guardado en NVS `smartpark-wifi` ([`WifiProvisioning::begin()`](../src/WifiProvisioning.cpp#L21)) |
| Barrera en `automatico` | Solo bloqueo de la apertura sin plazas libres | **Apertura y cierre automáticos** según la presencia que mide el HC-SR04 ([`AutomaticBarrier::update()`](../include/AutomaticBarrier.h#L48)) y cierre explícito protegido por E3 (1.3) |
| Uso del HC-SR04 | Consulta por voz; no intervenía en el control | Consulta por voz y **entrada de la lógica de la barrera** |
| Reportes | 4 mockups (RF15) | **Reporte implementado en Power BI** ([`SmartPark_Reportes.pbix`](../reports/powerbi/SmartPark_Reportes.pbix), [PDF](../reports/powerbi/SmartPark_Reportes.pdf)) con filtros por *Thing* y por fecha (RF17) |
| Flujo de datos | Consulta manual en la consola de DynamoDB | [`export_history.py`](../reports/powerbi/export_history.py) → CSV → Power BI (RF18), leyendo la tabla con `Query` o una exportación CSV de la consola (`--evidence`, usada en la entrega) |
| Skill de Alexa | 16 intents propios; órdenes de barrera en formato V1 | Los mismos 16 intents (2.12). Las órdenes usan el formato V2 con origen `voz`, y tras un cierre la skill lee el resultado y explica un bloqueo ([`1cb9985`](https://github.com/ciriarte-dev/smartpark-iot-final-project/commit/1cb9985); O1, A4) |

**Actores.**

| Actor | Rol |
|---|---|
| Conductor | Llega a la barrera y ocupa o libera plazas. Lo detectan el HC-SR04 (entrada) y los IR (plazas). |
| Encargado (usuario de Alexa) | Consulta la disponibilidad, abre o cierra la barrera y cambia el modo y el antirrebote por voz. Configura la red del objeto desde el portal cautivo. |
| Administrador | Genera el PIN de vinculación con `SmartParkPairingAdmin` y usa los reportes de Power BI para decidir. |
| Objeto inteligente | Thing `smartpark-grupo9-01`: mide, decide en el Edge, actúa y publica el estado y el histórico. |

**Escenario.** El encargado enciende el objeto en un parqueo nuevo. Sin red guardada, el ESP32 abre el portal `SmartPark-Config` y el encargado elige la red desde el celular. En `automatico`, llega un vehículo: el HC-SR04 lo confirma en 3 lecturas seguidas (≈ 1,5 s) y, si hay una plaza confirmada libre, la barrera se abre; cuando la entrada queda despejada, se cierra sola. Con las cuatro plazas ocupadas, la barrera no se abre y la LCD muestra `APERTURA BLOQ.`. Cada movimiento y cada cambio de plaza quedan en `SmartParkHistory`, y el administrador revisa en Power BI la ocupación, la saturación y las aperturas por origen. La maqueta final se ve en 2.3.

**Límites.**
- El SG90 no tiene realimentación: la posición de la barrera es una estimación por tiempo (`SERVO_TRAVEL_MS = 700` ms, [`config.example.h`](../include/config.example.h#L62)).
- La barrera no es un dispositivo de seguridad. Si el HC-SR04 detecta un vehículo durante un cierre automático, la barrera se vuelve a abrir ([`AutomaticBarrier.h`](../include/AutomaticBarrier.h#L58)), pero el sensor solo ve la zona de entrada, no el espacio bajo el brazo.
- **Límite de 60 min de AWS.** Para limitar el consumo en la demo, la conexión con AWS se corta tras 60 min conectados acumulados y no vuelve hasta reiniciar (`AWS_DEMO_MAX_CONNECTED_MS`, [`config.example.h`](../include/config.example.h#L103)). El control local sigue activo.

**Restricciones del enunciado (§2).**

| Restricción | Cumplimiento |
|---|---|
| LEDs no como únicos actuadores | Servo SG90 (barrera) y LCD 16×2, además de los 8 LEDs (1.2) |
| Uso justificado del ultrasónico | El HC-SR04 detecta el vehículo en la barrera y decide E3, E5 y E6; los IR no ven la entrada (1.2) |
| Actuadores a ≤ 12 V DC | Todo a 5 V o menos: USB para el ESP32 (el pin 5V/VIN alimenta la LCD y el HC-SR04; el pin 3V3, los IR y el servo; los LEDs, los GPIO a 3,3 V) (2.3) |
| Vinculación usuario ↔ *Thing* | PIN temporal de 300 s y 3 intentos (RF7–RF9, diagrama 18 en 2.5) |
| Seguridad de la P4 | TLS mutuo X.509, sin certificados ni claves en el repositorio y plantillas de mínimo privilegio; en la consola siguen los permisos amplios de la P4 (O4) y el endpoint sigue en la plantilla (O13) (3.3) |

### 1.2 Justificación de los objetos, sensores y actuadores

**Cantidad de objetos: uno.** El caso de uso es un parqueo con una sola entrada. Un ESP32 alcanza para todo el hardware: 4 IR, 8 LEDs, el servo, el HC-SR04 y la LCD por I²C usan 17 GPIO ([`config.example.h`](../include/config.example.h#L42-L75)). La regla del Edge necesita en el mismo controlador las plazas (IR) y la entrada (HC-SR04), así la barrera decide sin red. Un segundo objeto (por ejemplo, una barrera de salida) no agrega información a los reportes de este caso y duplicaría el costo de hardware y de AWS. El sistema ya admite más parqueos: la tabla usa `thingName` como clave de partición (2.9) y el reporte filtra por *Thing* (2.13).

| Componente | Cantidad | Variable / acción | Por qué esa cantidad y tipo | Alternativas descartadas |
|---|---|---|---|---|
| Sensor IR de reflexión (digital) | 4 (uno por plaza) | Plaza ocupada / libre | La disponibilidad se decide **por plaza**: un sensor por plaza permite contar y saber cuál está libre. Es digital y sin contacto. El antirrebote por software (50–1000 ms) filtra el ruido. | Contador único en la entrada (pierde la plaza concreta y acumula error); ultrasónico por plaza (más caro, 2 GPIO por plaza). |
| HC-SR04 (ultrasónico) | 1 (frente a la barrera) | Distancia y presencia en la entrada (umbral de 15 cm con histéresis de 3 cm) | Responde algo que los IR no ven: **si hay un vehículo esperando en la barrera**. Decide la apertura automática y confirma la entrada libre antes de cerrar. | Un quinto IR en la entrada (da sí/no, sin distancia ni umbral configurable). |
| Servo SG90 | 1 | Barrera 0° (cerrada) ↔ 90° (abierta) | Dos posiciones con una sola señal PWM. Es el actuador que no es LED que exige el enunciado. | Motor DC con puente H (necesita finales de carrera); solenoide (carrera corta, consumo sostenido). |
| LED rojo + LED verde | 8 (2 por plaza) | Indicación local de ocupación | El conductor ve desde la entrada qué plaza está libre. Ambos apagados indica `desconocido`. | LED RGB (más pines o un driver). |
| LCD 16×2 con PCF8574 | 1 | Plazas libres y ocupadas; `APERTURA BLOQ.` o `PARQUEO LLENO` | Explica en el sitio el motivo de un bloqueo, también sin conexión. El módulo I²C usa 2 GPIO. | Solo LEDs (no explican el bloqueo). |

**Reapertura del portal sin pulsador.** El portal se reabre por Serial con `WIFI_CONFIG` o `WIFI_RESET CONFIRM` ([`main.cpp`](../src/main.cpp#L117-L119)) y se abre solo cuando falla la red guardada ([`WifiProvisioning::step()`](../src/WifiProvisioning.cpp#L133-L137)). RF16 da el pulsador como ejemplo, no como obligación, y este mecanismo no exige reprogramar (D1).

### 1.3 Requerimientos funcionales

RF1–RF9 vienen de la P3 y RF10–RF14 de la P4. RF15 (mockups) queda reemplazado por RF17. El estado de cada RF está en 5.1 y las pruebas, en 4.1.

| ID | Requerimiento (verificable) | Implementación |
|---|---|---|
| RF1 | Capturar la distancia cada 500 ms (`SENSOR_INTERVAL_MS`) y el estado de cada plaza muestreando los IR cada 10 ms (`IR_SAMPLE_MS`), con antirrebote configurable de 50 a 1000 ms. | [`UltrasonicSensor::measure()`](../src/UltrasonicSensor.cpp#L11), [`Parking::update()`](../src/Parking.cpp#L35) |
| RF2 | Reportar en `state.reported` la distancia y la presencia de la misma muestra, la barrera, las plazas, los conteos, el modo y los parámetros, por evento y con respaldo cada 30 s (`AWS_REPORT_INTERVAL_MS`). Sin lectura válida, enviar `null` en distancia y presencia. | [`AwsIoTManager::report()`](../src/AwsIoTManager.cpp#L476), [`step()`](../src/AwsIoTManager.cpp#L543) |
| RF3 | Recibir el `delta`, aplicarlo (barrera, modo, antirrebote) y confirmarlo en `reported`. | [`receive()`](../src/AwsIoTManager.cpp#L384), [`applyDesired()`](../src/AwsIoTManager.cpp#L296), [`applyPending()`](../src/AwsIoTManager.cpp#L29) |
| RF4 | Responder por voz las consultas de sensores leyendo `reported` del Thing vinculado, solo con datos de ≤ 180 s, y distinguir un dato desactualizado de uno ausente. | [`sensor_handlers.py`](../lambda/handlers/sensor_handlers.py), [`ShadowService.get_reported_fields`](../lambda/services/shadow_service.py#L41) |
| RF5 | Abrir y cerrar la barrera por voz escribiendo en `desired`. | [`barrier_handlers.py`](../lambda/handlers/barrier_handlers.py), [`set_barrier`](../lambda/services/shadow_service.py#L90) |
| RF6 | Responder el estado reportado de la barrera. | [`EstadoBarreraHandler`](../lambda/handlers/barrier_handlers.py#L59) |
| RF7 | Vincular usuario ↔ Thing con PIN temporal (300 s, 3 intentos) que persiste entre sesiones. | [`binding_handlers.py`](../lambda/handlers/binding_handlers.py), [`dynamodb_service.py`](../lambda/services/dynamodb_service.py) |
| RF8 | Resolver el Thing por `context.System.user.userId` y guiar al usuario si no hay vinculación. | [`bound_device()`](../lambda/handlers/common.py#L13) |
| RF9 | Validar que el Thing exista y permitir cambiar y eliminar la vinculación por voz. | [`CambiarVinculacionHandler`, `DesvincularParqueoHandler`](../lambda/handlers/binding_handlers.py#L30) |
| RF10 | Disparar la regla `SmartParkHistoryIngest` con cada mensaje de `smartpark/+/history/v1` e invocar `SmartParkHistoryProcessor`. | [`iot-rule.example.json`](../aws/history/iot-rule.example.json), [`HistoryPublisher::publish()`](../src/HistoryPublisher.cpp#L135) |
| RF11 | Validar tipos, rangos y coherencia; descartar los eventos inválidos sin guardarlos; agregar `thingName`, `schemaVersion` y `receivedAt`; guardar en `SmartParkHistory` sin duplicados por `eventId`. | [`validate_event()`](../lambda/history_lambda_function.py#L87), [`lambda_handler`](../lambda/history_lambda_function.py#L115) |
| RF12 | Registrar cada cambio de la barrera (`barrier_changed`) con su origen: `voz`, `edge`, `nube` o `legado`. | [`HistoryPublisher::observeBarrier()`](../src/HistoryPublisher.cpp#L81), [`validate_barrier()`](../lambda/history_lambda_function.py#L74) |
| RF13 | Lógica automática en el Edge (reglas E1–E6, abajo). | [`Parking`](../src/Parking.cpp), [`AutomaticBarrier`](../include/AutomaticBarrier.h), [`applyPending()`](../src/AwsIoTManager.cpp#L29), [`loop()`](../src/main.cpp#L142), [`ParkingDisplay::update()`](../src/ParkingDisplay.cpp#L50) |
| RF14 | Reportar `modo` y `parametros_auto.antirrebote_ir_ms` en `reported`, y consultarlos y cambiarlos por voz a través de `desired`. | [`parking_handlers.py`](../lambda/handlers/parking_handlers.py), [`set_mode`, `set_debounce`](../lambda/services/shadow_service.py#L140), [`applyDesired()`](../src/AwsIoTManager.cpp#L296) |
| RF15 | Reemplazado por RF17 (los mockups de la P4 se implementaron en Power BI). | — |
| RF16 | Sin red guardada o si la red guardada falla durante 15 s, abrir el portal `SmartPark-Config` (WPA2, 180 s). Guardar en NVS solo un perfil que logró conectarse. Reintentar la red guardada cada 30 s. Reabrir el portal sin reprogramar (`WIFI_CONFIG`, `WIFI_RESET CONFIRM`). El control local sigue activo durante el portal. | [`WifiProvisioning::begin()`](../src/WifiProvisioning.cpp#L21), [`step()`](../src/WifiProvisioning.cpp#L115), [`saveConnectedProfile()`](../src/WifiProvisioning.cpp#L99), [`AwsIoTManager::networkStep()`](../src/AwsIoTManager.cpp#L189), [`SerialCommands.h`](../include/SerialCommands.h) |
| RF17 | Reporte en Power BI con datos reales de `SmartParkHistory`, filtros por *Thing* (`DimDispositivo`) y por rango de fechas (`DimCalendario`), e indicadores de ocupación, saturación, permanencia, aperturas por origen y calidad de datos. | [`SmartPark_Reportes.pbix`](../reports/powerbi/SmartPark_Reportes.pbix), [`modelo-y-tablas-powerbi.md`](../reports/powerbi/modelo-y-tablas-powerbi.md), [`medidas-smartpark.tmdl`](../reports/powerbi/medidas-smartpark.tmdl) |
| RF18 | Exportar `SmartParkHistory` a CSV con `DescribeTable` y `Query` por `thingName` y rango de `occurredAt`, con un perfil de solo lectura, y cargarlo en Power BI con Power Query. Frecuencia en RNF14. | [`export_history.py`](../reports/powerbi/export_history.py#L74), [`powerquery-transformaciones.pq`](../reports/powerbi/powerquery-transformaciones.pq), [README](../reports/powerbi/README.md) |
| RF19 | Atender las observaciones de la revisión de la P4, con acción y evidencia. | [Sección 6](#6-atención-de-observaciones-de-la-práctica-4-rf19) |

**Reglas del Edge (RF13).** Todas corren en el ESP32, también sin conexión.

| Regla | Comportamiento | Cambio respecto a la P4 | Implementación |
|---|---|---|---|
| E1 | Indicar cada plaza con su LED y mostrar `Libres:x/4 Oc:y` en la fila 0 de la LCD. | Sin cambios. | [`Parking::update()`](../src/Parking.cpp#L35), [`ParkingDisplay::update()`](../src/ParkingDisplay.cpp#L50) |
| E2 | En `automatico`, bloquear toda apertura (voz, Serial o automática) si no hay una plaza confirmada libre, y mostrar `APERTURA BLOQ.`. | Sin cambios. | [`openingBlocked()`](../include/Parking.h#L15), [`applyPending()`](../src/AwsIoTManager.cpp#L44) |
| E3 | Un cierre explícito (voz o Serial), en cualquier modo, solo se ejecuta si el HC-SR04 confirma la entrada libre: 3 lecturas válidas seguidas de ausencia (≥ 18 cm). Si no, la orden queda `bloqueada`. | **Modificada en [`e7be530`](https://github.com/ciriarte-dev/smartpark-iot-final-project/commit/e7be530).** En la P4 el cierre explícito se aceptaba siempre; ahora se evita bajar el brazo con un vehículo en la entrada. | [`applyPending()`](../src/AwsIoTManager.cpp#L44), [`main.cpp`](../src/main.cpp#L96), [`entranceClear()`](../include/AutomaticBarrier.h#L44) |
| E4 | Una orden remota vencida (> 30 s, `AWS_ORDER_TTL_S`) no mueve la barrera. | Sin cambios. | [`applyPending()`](../src/AwsIoTManager.cpp#L42-L43) |
| E5 | En `automatico`, abrir la barrera cuando el HC-SR04 confirma un vehículo (3 lecturas seguidas) y hay al menos una plaza confirmada libre. | **Nueva** (`e7be530`). | [`AutomaticBarrier::update()`](../include/AutomaticBarrier.h#L97) |
| E6 | Tras una apertura automática, cerrar con la primera lectura válida de ausencia. Si aparece un vehículo durante el cierre, volver a abrir. Una orden explícita o el paso a `manual` cancelan el ciclo automático. | **Nueva** (`e7be530`). | [`AutomaticBarrier.h`](../include/AutomaticBarrier.h#L76-L82), [reapertura](../include/AutomaticBarrier.h#L58), [cancelación](../include/AutomaticBarrier.h#L68) |

Los movimientos de E5 y E6 se registran en el histórico con origen `edge` ([`noteAutomaticMotion()`](../src/AwsIoTManager.cpp#L88)).

### 1.4 Requerimientos no funcionales

RNF1–RNF12 vienen de la P4; RNF13 y RNF14 son nuevos. Los métodos cumplen §2.2 del enunciado (≥ 10 repeticiones con media y máximo, integridad por identificador, objeto físico, evidencia en el repositorio). Los RNF sin prueba en vivo en el Proyecto Final quedan en 5.1 como ⬜ No verificado o 🔬 Verificado con prueba automática; no se quitó ninguno, porque todos siguen aplicando al sistema final.

| ID | Atributo | Valor declarado | Método de medición (origen de tiempo) | Prueba |
|---|---|---|---|---|
| RNF1 | Estabilidad prolongada | ≥ 30 min continuos con uso normal: 0 reinicios, 0 bloqueos, 0 reconexiones no provocadas. | Log serie completo con la hora del PC (banner `=== SmartPark V2` y `reconexiones=` de `STATUS`). | PNF-05 |
| RNF2 | Exactitud HC-SR04 | Error absoluto máximo ≤ 1 cm a 10, 20 y 30 cm. | Regla + ≥ 10 lecturas `DISTANCE` por distancia; media y máximo del error. | PNF-01 (P4) |
| RNF3 | Exactitud IR | ≥ 95 % de transiciones correctas (≥ 38 de 40: 5 entradas y 5 salidas por plaza). | Conteo frente a los LEDs y a los ítems `occupancy_changed` por `eventId`. | PA-02 |
| RNF4 | Respuesta por voz | ≤ 3,0 s desde el fin de la frase hasta el fin del movimiento estimado del servo. | Video ≥ 30 fps con el simulador y el servo en el mismo cuadro; ≥ 10 repeticiones. | — |
| RNF5 | Frecuencia de reporte | Shadow: por evento y respaldo cada 30 s; separación mínima de 10 s salvo control y presencia; ≤ 1000 solicitudes/día (200 reservadas a control). Histórico: muestra cada 300 s y ≤ 1 publicación cada 10 s. | Intervalos entre `AWS UPDATE` del log serie; intervalos entre ítems `sample` en DynamoDB. | PA-02 |
| RNF6 | Reconexión y sincronización | Tras un corte de 45 s, MQTT reconecta en ≤ 60 s y un `desired.modo` escrito durante el corte llega a `reported` en ≤ 70 s, desde que vuelve la red. | Log serie (`AWS MQTT/TLS conectado`, primer `AWS UPDATE`) y `update/accepted`; ≥ 10 cortes. | PA-02 (lógica) |
| RNF7 | Integridad del almacenamiento | ≥ 99 % de los eventos publicados en `SmartParkHistory`, verificado por identificador; 100 % de los inválidos descartados. | El `eventId` es `bootId-seq`, con `seq` consecutivo desde 1 en cada arranque ([`encode()`](../src/HistoryPublisher.cpp#L98-L103)). Cada `seq` publicado debe estar en la exportación; un hueco es un evento perdido. | PNF-05; PA-03 (inválidos) |
| RNF8 | Latencia de almacenamiento | ≤ 5 s desde `receivedAt` hasta el fin del `PutItem` (CloudWatch). Complementario: `receivedAt − occurredAt` ≤ 15 s. | Atributos del ítem y log de CloudWatch; ≥ 20 eventos. | — |
| RNF9 | Respuesta de la lógica automática | IR → LED ≤ 0,3 s. Vehículo en la entrada → fin de la apertura automática ≤ 2,7 s (3 lecturas de 500 ms + 0,5 s de desfase + 0,7 s de recorrido). Ausencia → fin del cierre automático ≤ 1,2 s (0,5 s + 0,7 s). | Video ≥ 30 fps o trazas `SERVO` con `t_ms`; ≥ 10 repeticiones de cada caso. | PNF-02 (P4), PNF-04 |
| RNF10 | Operación sin conexión | E1–E6 siguen operando. Los eventos se encolan en RAM (8 de barrera, 16 de plazas, 1 muestra) y se envían al reconectar; se pierden si la cola se llena o el ESP32 se reinicia. | Transiciones durante un corte frente a los `seq` recibidos al reconectar. | PA-02 |
| RNF11 | Costo | Costo mensual de un Thing < 0,30 USD sin capa gratuita, más la herramienta de reportes y el acceso a datos. | Cálculo con las frecuencias del código y las tarifas vigentes. | 5.7 |
| RNF12 | Seguridad | Sin certificados, claves, endpoint real ni *access keys* en el repositorio. TLS mutuo X.509. Mínimo privilegio en la política de IoT, en los roles y en el acceso de los reportes (solo `DescribeTable` y `Query`). Portal con clave WPA2 de 8 a 63 caracteres. | Revisión de `git ls-files`, `.gitignore` y plantillas (3.3). | PA-03, 3.3 |
| RNF13 | Configuración de red | ≤ 60 s desde que se guarda la red en el portal hasta `AWS MQTT/TLS conectado`. Con una clave incorrecta, el portal sigue abierto y el perfil anterior se conserva. | Log serie con hora y video del celular desde "Guardar"; ≥ 10 configuraciones. | PNF-03, PF-05 |
| RNF14 | Actualidad de los reportes | ≤ 24 h entre que un dato se guarda en DynamoDB y aparece en el reporte (una exportación diaria). En la demo, ≤ 5 min (exportación + **Actualizar**). | `receivedAt` del último evento frente a la hora en que se ve en Power BI; ≥ 10 repeticiones. | PNF-06 |

**Justificación de los valores.** 3 s es lo que un usuario espera tras la respuesta de Alexa antes de repetir la orden. 0,3 s es imperceptible para quien mira el LED. Los tiempos de E5 y E6 salen del muestreo (`SENSOR_INTERVAL_MS`) y del recorrido estimado (`SERVO_TRAVEL_MS`). Los 5 s de almacenamiento bastan para reportes que se consultan después. Los 60/70 s de RNF6 salen del *backoff* ([`failedAttempt()`](../src/AwsIoTManager.cpp#L232)). Los 60 s de RNF13 suman la prueba de la red en el portal (10 s), NTP y el handshake TLS. Las 24 h de RNF14 alcanzan para decidir horarios y tarifas, que no se deciden en tiempo real.

### 1.5 Trazabilidad de los requerimientos

| Req. | Componente / clase / archivo | Diagrama | Prueba |
|---|---|---|---|
| RF1 | `UltrasonicSensor`, `Parking` | 2.1, 2.4, 2.6 | PF-01, PNF-01, PA-02 |
| RF2 | `AwsIoTManager::report()` | 2.5, 2.8, 2.11 | PF-01, PA-02 |
| RF3 | `AwsIoTManager::applyDesired()` / `applyPending()` | 2.5, 2.8 | PF-02, PF-04, PA-02 |
| RF4–RF6 | `sensor_handlers`, `barrier_handlers`, `ShadowService` | 2.4, 2.5, 2.12 | PF-02, PF-07, PA-03 |
| RF7–RF9 | `binding_handlers`, `DynamoDBService`, `SmartParkPairingAdmin` | 2.2, 2.5 (18), 2.9, 2.12 | PA-03 |
| RF10 | `HistoryPublisher`, regla `SmartParkHistoryIngest` | 2.2, 2.5, 2.10 | PF-03, PNF-05, PA-02 |
| RF11 | `history_lambda_function.validate_event()` | 2.5, 2.9 | PA-03 |
| RF12 | `HistoryPublisher::observeBarrier()`, `validate_barrier()` | 2.5 | PF-03, PF-06, PF-08, PA-03 |
| RF13 | `Parking`, `AutomaticBarrier`, `applyPending()`, `ParkingDisplay` | 2.5, 2.6 | PNF-02, PF-06, PF-07, PNF-04, PA-02 |
| RF14 | `parking_handlers`, `ShadowService.set_mode/set_debounce`, `applyDesired()` | 2.5, 2.8, 2.12 | PF-04, PA-03 |
| RF16 | `WifiProvisioning`, `AwsIoTManager::networkStep()`, `SerialCommands` | 2.3, 2.4, 2.7 | PF-05, PNF-03, PA-02 |
| RF17 | Power BI: `DimDispositivo`, `DimCalendario`, medidas DAX | 2.13 | PF-08, PNF-06 |
| RF18 | `export_history.py`, Power Query | 2.2, 2.9, 2.13 | PF-08, PNF-06, PA-03 |
| RF19 | Tabla de la sección 6 | — | Evidencia de cada fila |
| RNF1–RNF14 | ver 1.4 | 2.6, 2.7, 2.11 | PNF-01 a PNF-06, PA-01 a PA-03, 3.3, 5.7 |

## 2. Análisis y Diseño

Los diagramas que cambian respecto a la P4 están en [`diagrams/proyecto-final/`](diagrams/proyecto-final/), con su fuente `.mmd` o `.html`; los que no cambian se enlazan desde su ubicación original.

### 2.1 Diagrama de bloques

![Diagrama de bloques del Proyecto Final](diagrams/proyecto-final/01-bloques.png)

Fuente: [`01-bloques.mmd`](diagrams/proyecto-final/01-bloques.mmd). El ESP32 separa el trabajo en dos contextos:
- **`loop()`** lee los sensores, decide (E1–E6) y acciona.
- **La tarea FreeRTOS `smartpark-aws`** es la única que usa la radio WiFi: ejecuta el portal (`WifiProvisioning`), MQTT y el histórico.

Se comunican por colas de un elemento y por una solicitud atómica de WiFi ([`requestWifiConfiguration()`](../src/AwsIoTManager.cpp#L94)): una red lenta o el portal abierto nunca detienen la lógica local.

### 2.2 Diagrama de arquitectura

![Arquitectura del Proyecto Final](diagrams/proyecto-final/02-arquitectura.png)

Fuente: [`02-arquitectura.html`](diagrams/proyecto-final/02-arquitectura.html). Hay tres flujos:
- **Control:** Alexa → `SmartParkAlexaBackend` → Shadow → ESP32.
- **Histórico:** ESP32 → `smartpark/+/history/v1` → `SmartParkHistoryIngest` → `SmartParkHistoryProcessor` → `SmartParkHistory`.
- **Reportes (nuevo):** `SmartParkHistory` → [`export_history.py`](../reports/powerbi/export_history.py) → CSV → Power BI. El exportador lee la tabla con `Query` y un perfil de solo lectura (`--profile`) o procesa una exportación CSV de la consola (`--evidence`); la entrega usó la segunda (2.13).

### 2.3 Diagrama de circuito

![Circuito del Proyecto Final](diagrams/proyecto-final/03-circuito.png)

Fuente: [`03-circuito.excalidraw`](diagrams/proyecto-final/03-circuito.excalidraw), construido con los pines de [`config.example.h`](../include/config.example.h#L41-L75) y el montaje descrito en [`firmware-v2.md`](firmware-v2.md#cableado-del-montaje). Todo se alimenta por el USB del ESP32 y todas las masas están unidas a su GND.

| Componente | Señal | GPIO | Alimentación |
|---|---|---|---|
| HC-SR04 | TRIG | [32](../include/config.example.h#L42) | 5 V (pin VIN) |
| HC-SR04 | ECHO (directo al GPIO) | [35](../include/config.example.h#L43) | 5 V (pin VIN) |
| Servo SG90 | PWM, 50 Hz | [18](../include/config.example.h#L55) | 3V3 |
| LCD 16×2 + PCF8574 (I²C `0x27`) | SDA / SCL (directos) | [21 / 22](../include/config.example.h#L75) | 5 V (pin VIN) |
| Plaza 1 | IR / LED rojo / LED verde | [34 / 17 / 13](../include/config.example.h#L68) | IR: 3V3; LEDs: GPIO → R → GND |
| Plaza 2 | IR / LED rojo / LED verde | [36 / 14 / 19](../include/config.example.h#L68) | IR: 3V3; LEDs: GPIO → R → GND |
| Plaza 3 | IR / LED rojo / LED verde | [39 / 23 / 25](../include/config.example.h#L68) | IR: 3V3; LEDs: GPIO → R → GND |
| Plaza 4 | IR / LED rojo / LED verde | [33 / 26 / 27](../include/config.example.h#L68) | IR: 3V3; LEDs: GPIO → R → GND |

- **Resistencias:** una en serie con cada LED; el montaje usa 4 de 220 Ω y 4 de 330 Ω, y el repositorio no registra qué valor lleva cada color ([`firmware-v2.md`](firmware-v2.md#cableado-del-montaje)).
- **Entradas:** los GPIO 34, 35, 36 y 39 solo admiten entrada; los IR son activos en bajo (`IR_OCCUPIED_LEVEL = LOW`, [L70](../include/config.example.h#L70)).
- **Niveles:** ECHO y SDA/SCL llegan directos al ESP32; el divisor en ECHO y el traductor de nivel I²C quedan como recomendación (8).
- **Alimentación del servo:** el SG90 toma 3,3 V del pin 3V3 ([`firmware-v2.md`](firmware-v2.md#cableado-del-montaje)). El diagrama la marca como "ver O3": la fuente propia de 5 V que pedía O3 no se instaló (sección 6). En el video de PF-06 el brazo completa los 3 ciclos y cada recorrido dura unos 0,2 s (PNF-04).
- **Portal:** no hay pulsador de reapertura (1.2).

<img src="evidencias/montaje/maqueta-final-pf06.jpg" alt="Maqueta final con las 4 plazas, la LCD, el servo y el HC-SR04" width="560">

*Maqueta final: cuadro de 1,0 s de [`video-ciclos.mp4`](evidencias/proyecto-final/PF-06/video-ciclos.mp4), grabado por Henry (PF-06, commit `d3bb01a`) y extraído por Carlos (`3337e87`). Se ven las 4 plazas con sus IR y LEDs, la LCD, el servo con el brazo y el HC-SR04 frente a la entrada. La foto del montaje en protoboard de la P4 está en [`foto-circuito-protoboard.jpeg`](evidencias/montaje/foto-circuito-protoboard.jpeg).*

### 2.4 Diagramas de clases

**Firmware.**

![Clases del firmware](diagrams/proyecto-final/04-clases-firmware.png)

Fuente: [`04-clases-firmware.mmd`](diagrams/proyecto-final/04-clases-firmware.mmd). Clases nuevas respecto a la P4:
- **`AutomaticBarrier`** ([`AutomaticBarrier.h`](../include/AutomaticBarrier.h)): máquina de estados de E3, E5 y E6. Solo lee el sensor y la ocupación, y pide movimientos a `BarrierServo`.
- **`WifiProvisioning`** ([`WifiProvisioning.h`](../include/WifiProvisioning.h)): encapsula WiFiManager y el perfil en NVS. La usa solo `AwsIoTManager`, desde la tarea de red.

**Lambdas.**

![Clases de las Lambdas](diagrams/proyecto-final/05-clases-lambdas.png)

Fuente: [`05-clases-lambdas.mmd`](diagrams/proyecto-final/05-clases-lambdas.mmd), con el código de `main` después de [`1cb9985`](https://github.com/ciriarte-dev/smartpark-iot-final-project/commit/1cb9985). Las tres funciones conservan la estructura de la P4 ([informe de la P4, §2.4.2](informe-practica-4.md#242-funciones-lambda)). Cambios en la skill:
- **`ShadowService`:** `set_barrier()` escribe la orden V2 y devuelve su `id`; `close_result()` hace un solo GET con `_get_shadow()` y compara el `id`, el resultado y la presencia con `_close_outcome()`.
- **`CerrarBarreraHandler`:** ya no hereda de `AbrirBarreraHandler`. Guarda el `id` en la sesión (`cierre_pendiente`) y responde con `close_message()`, que también usa `EstadoBarreraHandler` mientras quede un cierre pendiente.

### 2.5 Diagramas de secuencia

| Caso | Diagrama | Cambio respecto a la P4 |
|---|---|---|
| Consulta de un sensor por voz | [06](diagrams/06-secuencia-consulta.png) | Sin cambios |
| Orden de barrera por voz | [07 actualizado](diagrams/proyecto-final/07-secuencia-comando.png) | Orden V2 con origen `voz`, lectura del resultado del cierre y bloqueo E3 |
| Cambio de modo por voz | [07b](diagrams/07b-secuencia-modo.png) | Sin cambios |
| Almacenamiento de un dato | [08](diagrams/08-secuencia-almacenamiento.png) | Sin cambios |
| Edge: indicación de plaza (E1) | [09](diagrams/09-secuencia-edge-plaza.png) | Sin cambios |
| Edge: bloqueo de apertura (E2) | [10 actualizado](diagrams/proyecto-final/10-secuencia-edge-bloqueo.png) | Agrega la apertura automática (E5) y el bloqueo con la barrera en movimiento |
| Edge: apertura y cierre automáticos (E5, E6) | [15](diagrams/proyecto-final/15-secuencia-edge-automatica.png) | Nuevo |
| Configuración de red por portal cautivo (RF16) | [17](diagrams/proyecto-final/17-secuencia-portal.png) | Nuevo (en 2.7) |
| Vinculación usuario ↔ *Thing* con PIN (RF7–RF9) | [18](diagrams/proyecto-final/18-secuencia-vinculacion.png) | Nuevo: la P4 no tenía este diagrama |

![Orden de barrera por voz](diagrams/proyecto-final/07-secuencia-comando.png)

Fuente: [`07-secuencia-comando.mmd`](diagrams/proyecto-final/07-secuencia-comando.mmd). La skill escribe `desired.orden_barrera` con `set_barrier()`. Al abrir, solo confirma la solicitud. Al cerrar, guarda el `id` en la sesión, lee el Shadow una vez con `close_result()` y responde según `ultima_orden` (respuestas en 2.12). En el ESP32 rigen E2, E3 y E4.

![Apertura y cierre automáticos](diagrams/proyecto-final/15-secuencia-edge-automatica.png)

Fuente: [`15-secuencia-edge-automatica.mmd`](diagrams/proyecto-final/15-secuencia-edge-automatica.mmd). Los movimientos llegan al histórico con `origin = edge`; en la Nube no corre ninguna regla automática (2.6).

![Vinculación con PIN](diagrams/proyecto-final/18-secuencia-vinculacion.png)

Fuente: [`18-secuencia-vinculacion.mmd`](diagrams/proyecto-final/18-secuencia-vinculacion.mmd).
- El administrador genera el PIN con [`generate()`](../lambda/administration/pairing_service.py#L20): comprueba que el *Thing* exista y guarda, en una transacción, la ventana del usuario (`PAIRUSER#…`, 3 intentos) y el PIN (`PAIR#…`), ambos con 300 s de vida.
- [`authorize_code()`](../lambda/services/dynamodb_service.py#L60) descuenta un intento **antes** de comparar el PIN, así que un error nunca devuelve el intento.
- [`save_binding()`](../lambda/services/dynamodb_service.py#L107) borra el PIN, guarda `userId → thingName` y consume la ventana en una sola transacción: el mismo PIN no sirve dos veces.

### 2.6 Lógica de control (Edge / Nube)

**Modo de operación** ([`11-estados-control.mmd`](diagrams/proyecto-final/11-estados-control.mmd)). El modo y el antirrebote se guardan en NVS y sobreviven a un reinicio.

![Estados del modo de control](diagrams/proyecto-final/11-estados-control.png)

**Barrera automática** ([`11b-estados-barrera.mmd`](diagrams/proyecto-final/11b-estados-barrera.mmd), [`AutomaticBarrier::update()`](../include/AutomaticBarrier.h#L48)). Una orden explícita o el paso a `manual` dejan la barrera en `EsperandoRearme`, para que la lógica automática no deshaga lo que pidió una persona.

![Estados de la barrera automática](diagrams/proyecto-final/11b-estados-barrera.png)

**Plaza:** sin cambios ([12](diagrams/12-estados-plaza.png)).

**Ubicación de las reglas.** E1–E6 corren en el Edge: dependen solo de datos locales (IR, HC-SR04, posición estimada del servo) y deben cumplirse sin red (RNF10). Llevarlas a la Nube:
- agregaría un viaje Shadow → regla → Lambda → `desired` → `delta` por decisión;
- crearía una carrera entre el último `reported` y la orden;
- dejaría la barrera sin control justo cuando falla la red.

La Nube guarda el histórico y alimenta los indicadores de los reportes (2.13). Las reglas de Nube para un uso real están en 8.

**Convivencia de la voz con la lógica automática.**

| Situación | Resultado |
|---|---|
| `automatico` sin plazas libres + *"abrir"* | `bloqueada` (E2); LCD `APERTURA BLOQ.` |
| Cualquier modo + *"cerrar"* con algo en la entrada | `bloqueada` (E3) |
| Orden por voz durante un ciclo automático | La orden se ejecuta y el ciclo automático se cancela (`EsperandoRearme`) |
| Orden Serial y remota en la misma vuelta | Prevalece la Serial ([`applyPending()`](../src/AwsIoTManager.cpp#L38)) |

El resultado real de cada orden queda en `reported.ultima_orden`. Tras un cierre por voz, la skill hace un solo GET del Shadow y, si el `id` coincide, explica si la orden quedó `aceptada`, `bloqueada`, `vencida` o `no_disponible` ([`close_result()`](../lambda/services/shadow_service.py#L101-L113), A4). Una apertura bloqueada por E2 no se explica: la skill solo responde que la solicitó.

### 2.7 Arranque y configuración de red

**Red WiFi (RF16).** Fuente: [`14a-arranque-wifi.mmd`](diagrams/proyecto-final/14a-arranque-wifi.mmd).

![Arranque y configuración de la red WiFi](diagrams/proyecto-final/14a-arranque-wifi.png)

- **Arranque** ([`begin()`](../src/WifiProvisioning.cpp#L21)): lee el perfil de NVS. Si hay uno, se asocia; si no, abre el portal `SmartPark-Config`.
- **Primer fallo de un corte:** si la red guardada no responde en 15 s, se ofrece el portal **una vez por corte** ([`step()`](../src/WifiProvisioning.cpp#L133-L137)); un corte largo no deja el portal abierto todo el tiempo.
- **Duración del portal:** 180 s; después la red guardada se reintenta cada 30 s.
- **Validación antes de guardar:** WiFiManager prueba la red elegida durante 10 s y el perfil se guarda solo si se conectó y tiene IP ([`saveConnectedProfile()`](../src/WifiProvisioning.cpp#L99-L113)). Una clave incorrecta deja el portal abierto y no borra la red anterior.
- **Reapertura sin reprogramar:** `WIFI_CONFIG`, o `WIFI_RESET CONFIRM` para borrar el perfil y abrir el portal.
- **Portal no disponible:** sin una clave AP de 8 a 63 caracteres en `secrets.h`, el portal no se abre ([`openPortal()`](../src/WifiProvisioning.cpp#L75-L78)); nunca queda un punto de acceso abierto.

![Configuración de red por portal cautivo](diagrams/proyecto-final/17-secuencia-portal.png)

Fuente: [`17-secuencia-portal.mmd`](diagrams/proyecto-final/17-secuencia-portal.mmd): del celular al primer GET del Shadow, con el caso de la clave incorrecta ([`networkStep()`](../src/AwsIoTManager.cpp#L189-L208), [`connectStep()`](../src/AwsIoTManager.cpp#L243-L281)).

**Sesión AWS.** Fuente: [`14b-sesion-aws.mmd`](diagrams/proyecto-final/14b-sesion-aws.mmd).

![Sesión AWS](diagrams/proyecto-final/14b-sesion-aws.png)

- **Conexión:** solo con WiFi y el portal cerrado ([`connectStep()`](../src/AwsIoTManager.cpp#L243-L281)).
- **Sincronización:** tras conectar, pide el Shadow completo (GET) y aplica el `desired` que quedó sin aplicar (RNF6).
- **Cambio de red:** cierra la sesión, invalida las órdenes en cola y reinicia los intentos ([`networkStep()`](../src/AwsIoTManager.cpp#L189-L208)).
- **Límites:** la espera entre reintentos crece hasta `AWS_RETRY_MAX_MS` (300 s). Desde [`fc0aa`](https://github.com/ciriarte-dev/smartpark-iot-final-project/commit/fc0aa) el contador de intentos se reinicia cada vez que el WiFi se reasocia ([`networkStep()`](../src/AwsIoTManager.cpp#L201-L207)). Con el WiFi activo y AWS inaccesible, tras 10 intentos (`AWS_MAX_CONNECTION_ATTEMPTS`) no reintenta hasta reasociar o reiniciar (O2). Rige el límite de 60 min (1.1).

### 2.8 Especificación del documento Shadow

Shadow clásico del Thing `smartpark-grupo9-01`. El ESP32 escribe `reported` ([`report()`](../src/AwsIoTManager.cpp#L476-L542)) y la skill escribe `desired` ([`_update_desired`](../lambda/services/shadow_service.py#L150)).

| Atributo | Tipo | Valores válidos | Sección | Escribe / lee |
|---|---|---|---|---|
| `barrera` | string \| null | `abierta`, `cerrada`; `null` sin posición estimada | reported / desired | ESP32 / clientes V1 |
| `barrera_posicion_estimada` | bool | `true` tras un recorrido completo | reported | ESP32 |
| `distancia_cm` | number \| null | 2–400, 1 decimal; `null` sin lectura válida | reported | ESP32 / skill |
| `vehiculo_detectado` | bool \| null | `true` ≤ 15 cm, `false` ≥ 18 cm, de la misma muestra | reported | ESP32 / skill |
| `slots."1"`…`"4"` | string | `libre`, `ocupado`, `desconocido` | reported | ESP32 / skill |
| `ocupados`, `disponibles`, `capacidad` | int | 0–4 | reported | ESP32 / skill |
| `lleno`, `bloqueo_apertura` | bool | `ocupados == capacidad`; `automatico` y `disponibles == 0` | reported | ESP32 |
| `modo` | string | `manual`, `automatico` | reported / desired | ESP32 / skill |
| `parametros_auto.antirrebote_ir_ms` | int | 50–1000 | reported / desired | ESP32 / skill |
| `ultima_orden` | objeto | `id`, `objetivo`, `origen` (`voz`, `nube`, `edge`, `legado`), `resultado` (`aceptada`, `bloqueada`, `vencida`, `no_disponible`) | reported | ESP32 / skill (A4) |
| `orden_barrera` | objeto | `id` (1–32 `[A-Za-z0-9_-]`; la skill usa 32 hexadecimales de `uuid4`), `objetivo`, `origen` (`voz`/`nube`), `solicitada_ms` (epoch ms), `vence_s` (epoch s, 30 s después) | desired | skill (V2, O1, [`set_barrier()`](../lambda/services/shadow_service.py#L90-L99)); ESP32 ([`applyDesired()`](../src/AwsIoTManager.cpp#L327-L355)) |

Ejemplos de `desired` (skill) y de `reported` tras un cierre por voz bloqueado por E3 (vehículo a 9,8 cm). La skill pone `desired.barrera` en `null` para que la orden V1 heredada no compita con la V2:

```json
{"state": {"desired": {"barrera": null, "orden_barrera": {"id": "3f9c0d7a5e2b4c18a6d1e0b97f4c2a65",
  "objetivo": "cerrada", "origen": "voz", "solicitada_ms": 1765300000123, "vence_s": 1765300030}}}}
{"state": {"desired": {"modo": "automatico"}}}
{"state": {"reported": {"barrera": "abierta", "barrera_posicion_estimada": true,
  "slots": {"1": "ocupado", "2": "libre", "3": "libre", "4": "libre"},
  "ocupados": 1, "disponibles": 3, "capacidad": 4, "modo": "automatico",
  "lleno": false, "bloqueo_apertura": false, "parametros_auto": {"antirrebote_ir_ms": 120},
  "ultima_orden": {"id": "3f9c0d7a5e2b4c18a6d1e0b97f4c2a65", "objetivo": "cerrada", "origen": "voz", "resultado": "bloqueada"},
  "distancia_cm": 9.8, "vehiculo_detectado": true}}}
```

**Reglas de aplicación de `desired`.**
- El firmware ordena las respuestas por `version` y descarta una orden de barrera con más de 30 s (E4).
- Una orden V1 (`desired.barrera`) se identifica por `metadata.barrera.timestamp` y se registra con origen `legado`; una V2 (`orden_barrera`), por su `id`, con su origen ([`applyDesired()`](../src/AwsIoTManager.cpp#L327-L363)).

### 2.9 Modelo de datos de DynamoDB

![Modelo de datos](diagrams/13-modelo-datos.png)

Sin cambios respecto a la P4 ([`13-modelo-datos.mmd`](diagrams/13-modelo-datos.mmd), [informe de la P4, §2.8](informe-practica-4.md#28-modelo-de-datos-de-dynamodb)).
- **`SmartParkBindings`:** clave de partición `userId`. Guarda vinculaciones, PIN y ventanas de intentos.
- **`SmartParkHistory`** ([`table.example.json`](../aws/history/table.example.json), bajo demanda): clave de partición `thingName`; clave de ordenamiento `eventKey = occurredAt (13 dígitos) # eventId`, que ordena por tiempo y no admite duplicados; atributos `eventId`, `occurredAt`, `receivedAt`, `eventType`, `origin`, `schemaVersion` y el mapa `data`.

**Patrones de acceso y uso en los reportes.**

| # | Patrón | Operación | Clave / condición | Uso |
|---|---|---|---|---|
| P1 | Guardar sin duplicar | `PutItem` | `attribute_not_exists(thingName) AND attribute_not_exists(eventKey)` | `SmartParkHistoryProcessor` |
| P2 | Eventos de un Thing en un rango | `Query` | `thingName = :t AND eventKey BETWEEN :desde# AND :hasta#~` | `export_history.py` (todas las páginas de 2.13) |
| P3 | Último estado del objeto | `Query` | `thingName = :t`, `ScanIndexForward = false`, `Limit = 1` | Diagnóstico |
| P4 | Thing de un usuario | `GetItem` en `SmartParkBindings` | `userId = :u` | Skill |

Los reportes usan **un único patrón (P2)**: el script baja el rango completo y Power Query reparte los eventos por tipo (`eventos`, `ocupacion`, `barrera`, `muestras`). Leer una vez por Thing y rango cuesta menos que una consulta por indicador, y no hace falta un índice secundario porque los reportes siempre filtran por un Thing (A3). Los datos de la entrega no usaron este patrón: vinieron de una exportación CSV de la consola de DynamoDB, procesada con `--evidence` (2.13).

### 2.10 Reglas de AWS IoT y funciones Lambda

**Regla `SmartParkHistoryIngest`** ([`iot-rule.example.json`](../aws/history/iot-rule.example.json), SQL `2016-03-23`):

```sql
SELECT topic(2) AS thingName, topic(4) AS schemaVersion, eventId, occurredAt, eventType, origin, data,
       timestamp() AS receivedAt
FROM 'smartpark/+/history/v1'
```

- **Acción:** invoca `SmartParkHistoryProcessor`, con permiso `lambda:InvokeFunction` limitado a la regla ([`iot-invoke-permission.example.json`](../aws/history/iot-invoke-permission.example.json)).
- **Origen del `thingName`:** sale del tópico, y la política del dispositivo solo le permite publicar en su propio tópico ([`device-publish-policy.example.json`](../aws/history/device-publish-policy.example.json)); un Thing no puede escribir el histórico de otro.

| Lambda | Responsabilidad | Disparador | Permisos |
|---|---|---|---|
| `SmartParkAlexaBackend` | Consultas, órdenes, modo, antirrebote y vinculación | Alexa Skills Kit | [`alexa-execution-policy.example.json`](../lambda/iam/alexa-execution-policy.example.json) |
| `SmartParkHistoryProcessor` | Validar ([`validate_event()`](../lambda/history_lambda_function.py#L87)), enriquecer y guardar | Regla `SmartParkHistoryIngest` | [`processor-execution-policy.example.json`](../aws/history/processor-execution-policy.example.json) (`PutItem` sobre una tabla) |
| `SmartParkPairingAdmin` | Generar el PIN de vinculación | Invocación manual de un operador | [`admin-execution-policy.example.json`](../lambda/iam/admin-execution-policy.example.json) |

Tres funciones separadas porque difieren en **frecuencia** (el procesador corre por cada evento; la skill, cuando alguien habla) y en **permisos** (ninguna puede hacer el trabajo de otra). El acceso de los reportes es un script local de solo lectura (2.13), no una Lambda.

### 2.11 Política de reporte

| Canal | Cuándo publica | Límite en el código | Razón |
|---|---|---|---|
| Shadow, clase `Control` | Tras ejecutar o rechazar una orden, o aplicar modo / antirrebote | Reserva de 200 solicitudes/día (`AWS_RESERVED_CONTROL_UPDATES`) | El usuario espera la confirmación |
| Shadow, clase `Sensor` | Cambio de plaza, de presencia (3 muestras) o Δ distancia ≥ 10 cm | Separación mínima de 10 s, salvo presencia | Refleja cambios sin saturar la cuota |
| Shadow, clase `Periodic` | 30 s sin cambios (`AWS_REPORT_INTERVAL_MS`) | ≤ 800 ordinarias/día | Mantiene `reported` dentro de los 180 s que acepta la skill |
| Shadow `get` | Al conectar o reconectar | Usa la reserva | Recupera el `desired` sin aplicar |
| Histórico | Cada transición de plaza o barrera, más una muestra cada 300 s | ≤ 1 publicación cada 10 s; cola en RAM de 8 + 16 + 1 eventos | Los reportes necesitan cada transición; las muestras muestran la cobertura |

Constantes en [`config.example.h`](../include/config.example.h#L97-L121). El Shadow guarda el **estado actual** (lo que consulta Alexa); el histórico, la **secuencia de cambios** (lo que necesitan los reportes). Con 30 ingresos por plaza al día y 40 movimientos de barrera, el histórico suma ≈ 570 eventos/día por Thing (costo en 5.7).

**Por qué 30 s y 300 s.**
- La skill acepta datos de hasta 180 s. Con un respaldo cada 30 s, `reported` se renueva 6 veces en esa ventana: Alexa sigue respondiendo aunque se pierdan 5 publicaciones seguidas.
- En una sesión de 60 min (1.1) el respaldo suma 120 solicitudes, por debajo de las 800 ordinarias del día.
- La muestra cada 300 s da 288 puntos por día y Thing: alcanza para la cobertura de las páginas 4 y 6 (2.13) sin llenar la tabla de lecturas repetidas.

### 2.12 Diseño de la skill de Alexa

Invocación: **`parqueo inteligente`** (es-US), modelo [`es-US.smartpark-v2.final.json`](../alexa/es-US.smartpark-v2.final.json): 16 intents propios más `AMAZON.HelpIntent`, `CancelIntent`, `StopIntent` y `NavigateHomeIntent`, sin cambios respecto a la P4.

| Grupo | Intents (slot) | Acción en el Shadow o la tabla |
|---|---|---|
| Plazas | `ConsultarDisponiblesIntent`, `ConsultarOcupadosIntent`, `ConsultarEstacionamientoIntent` (`espacio`, 1–4) | Lee `disponibles`, `ocupados`, `slots.<n>` |
| Sensor de entrada | `ConsultarDistanciaIntent`, `ConsultarVehiculoIntent` | Lee `distancia_cm`, `vehiculo_detectado` (≤ 180 s) |
| Barrera | `AbrirBarreraIntent`, `CerrarBarreraIntent`, `EstadoBarreraIntent` | Escribe `desired.orden_barrera` (V2, origen `voz`). Tras un cierre, un GET de `reported.ultima_orden`; si el resultado aún no llegó, `EstadoBarreraIntent` lo vuelve a leer en la misma sesión sin reenviar la orden. Lee `reported.barrera` |
| Modo y parámetro (RF14) | `ConsultarModoIntent`, `ActivarModoAutomaticoIntent`, `ActivarModoManualIntent`, `ConsultarAntirreboteIntent`, `CambiarAntirreboteIntent` (`milisegundos`, 50–1000) | Lee y escribe `modo` y `parametros_auto.antirrebote_ir_ms` |
| Vinculación | `VincularParqueoIntent`, `CambiarVinculacionIntent` (`codigo`, 4 dígitos), `DesvincularParqueoIntent` | `SmartParkBindings` |

Frases de ejemplo en el [README](../README.md#ejemplos-de-frases-de-alexa). Un valor fuera de rango se rechaza en la Lambda sin escribir el Shadow ([`number_slot()`](../lambda/handlers/parking_handlers.py#L9)).

**Respuestas nuevas del cierre por voz** (diagrama 07 en 2.5; [`barrier_handlers.py`](../lambda/handlers/barrier_handlers.py#L4-L16), commit [`1cb9985`](https://github.com/ciriarte-dev/smartpark-iot-final-project/commit/1cb9985), Henry). Se verifican con PA-03; no hay grabación del simulador con esta versión.

| `reported.ultima_orden` con el mismo `id` | Respuesta |
|---|---|
| Todavía no llegó | *"Solicité cerrar la barrera. El dispositivo aún no ha confirmado el resultado."* |
| `aceptada` | *"El dispositivo aceptó la orden de cierre."* |
| `bloqueada`, con `vehiculo_detectado = true` y distancia válida en el mismo reporte | *"No puedo cerrar la barrera. El dispositivo bloqueó la orden y reportó un vehículo en la entrada. Retíralo e inténtalo nuevamente."* |
| `bloqueada`, sin esa presencia correlacionada | *"El dispositivo bloqueó el cierre. No puedo confirmar el motivo. Revisa la entrada antes de intentarlo de nuevo."* |
| `vencida` / `no_disponible` | *"El dispositivo informó que la orden de cierre venció."* / *"…que la barrera no estaba disponible para cerrar."* |

El mismo commit reescribe la bienvenida (*"¡Bienvenido a Parqueo Inteligente! Puedo abrir y cerrar la barrera, consultar los espacios disponibles y ocupados…"*) y la ayuda, con ejemplos de cada grupo de intents ([`system_handlers.py`](../lambda/handlers/system_handlers.py#L9-L23)).

### 2.13 Diseño de reportes y dashboards

**Herramienta: Power BI Desktop.**

| Alternativa | Por qué no |
|---|---|
| Amazon QuickSight | Licencia por usuario y acceso a la cuenta de AWS para cada lector. Para un solo parqueo, el costo no se justifica. |
| Grafana | Necesita un servidor y un conector a DynamoDB con credenciales guardadas en él. |
| Jupyter Notebooks | Bueno para análisis, pero el administrador no filtra ni explora sin programar. |
| Artefacto de Claude | No puede leer DynamoDB sin exponer credenciales en la página. |

Power BI no necesita servidor, trabaja sobre CSV, sincroniza filtros entre páginas y con DAX calcula tiempos entre eventos (permanencia, saturación, tiempo de apertura). El `.pbix` no guarda credenciales de AWS: solo lee los CSV del exportador.

**Flujo de datos (RF18).** Fuente: [`16-flujo-reportes.mmd`](diagrams/proyecto-final/16-flujo-reportes.mmd).

![Flujo de datos hacia los reportes](diagrams/proyecto-final/16-flujo-reportes.png)

1. [`export_history.py`](../reports/powerbi/export_history.py) tiene dos entradas. Con `--profile` llama a `DescribeTable` y `Query` (P2) con un perfil de solo lectura, y usa `Scan` solo con `--allow-scan`. Con `--evidence` procesa una exportación CSV de la consola de DynamoDB (fuente `evidence_csv`). **La entrega usó `--evidence`** con `results-3.csv` (3.5).
2. El script valida, quita duplicados, excluye las publicaciones manuales y escribe cuatro CSV más `resumen.json` (fuente, ventana, conteos y desglose por capacidad).
3. [Power Query](../reports/powerbi/powerquery-transformaciones.pq) tipa las columnas y convierte la hora a Bolivia.
4. El [modelo DAX](../reports/powerbi/dax-modelo-smartpark.dax) construye las dimensiones (`DimDispositivo`, `DimCalendario`, `DimHora`, `DimPlaza`, `DimOrigen`) y los hechos (`FactEstadoParqueo`, `FactOcupacionPlaza`, `FactEstancias`, `FactCiclosBarrera`); detalle en [`modelo-y-tablas-powerbi.md`](../reports/powerbi/modelo-y-tablas-powerbi.md).

**Filtros (RF17).** Las 6 páginas tienen dos segmentadores sincronizados: **Dispositivo (Thing)** (`thingName`, `DimDispositivo`) y **Rango de fechas** (`DimCalendario`).

| Página | Indicadores | Decisión que apoya | Datos (patrón P2 + filtro) |
|---|---|---|---|
| 1 · Resumen ejecutivo | Eventos por día, transiciones, aperturas y cierres, % de aperturas por voz, latencia mediana Δ0; auditoría de la exportación (fuente, hora, primer y último evento, leídos, duplicados, inválidos) | Saber si el parqueo se usa y si los datos están al día antes de decidir | `eventos` + `resumen.json` |
| 2 · Ocupación por plaza y hora (M1) | Mapa de calor del % de ocupación por plaza y franja horaria; por plaza: cobertura, entradas, salidas, minutos ocupada y transiciones | Horarios de mayor demanda, tarifas por hora, revisar un sensor IR con datos anómalos | `ocupacion` (`occupancy_changed`) + `muestras` |
| 3 · Barrera por origen (M2) | Aperturas y cierres por día y origen (`voz`, `edge`, `legado`, `nube`); por origen: ciclos completos, tiempo total abierta y duración media, mediana y máxima de la apertura | Cuánto se usa la voz frente a la operación local; si la barrera queda abierta demasiado tiempo | `barrera` (`barrier_changed`) |
| 4 · Saturación (M3) | Minutos con el parqueo lleno, minutos con bloqueo activo, episodios de lleno, vehículos en la entrada con el parqueo lleno; telemetría del HC-SR04 (distancia mínima, máxima y promedio, % de muestras con vehículo) | Si la capacidad alcanza o hace falta ampliar | `ocupacion` + `muestras` (`disponibles`, `modo`, `vehiculo_detectado`) |
| 5 · Permanencia (M4) | Permanencia media, mediana y P95 por plaza; rotación diaria; distribución por tramo; últimas 8 estancias | Tiempo máximo de estadía y tarifas por tramo | Pares `libre → ocupado → libre` de `ocupacion` |
| 6 · Calidad de datos | Integridad por sesión (`bootId`, M/N de `seq`), duración de la sesión, latencia Δ0 = `receivedAt − occurredAt` (media, mediana, máxima, % ≤ 15 s) | Confiar o no en los indicadores; detectar reinicios y pérdidas | `eventos` |

<img src="evidencias/proyecto-final/reportes/pagina-4.png" alt="Página 4 del reporte: saturación y telemetría del HC-SR04" width="640">

*Página 4 · Saturación, con 1003 eventos del 19-Nov al 9-Dic-2026 (PF-08). Reporte final de Isabella Montes (`.pbix` en `80dd238`, PDF en `43d1933`, PR #18); captura en `861d6a3`. Las páginas 1, 2, 3 y 6 están en 5.4, y las 6 capturas, en 9.6.*

Los indicadores de ocupación, saturación y permanencia usan solo la configuración de cuatro plazas (`capacidad = 4`), como indica el [README de Power BI](../reports/powerbi/README.md). Con ese filtro, el periodo observado suma ≈ 157,8 min.

## 3. Desarrollo e Implementación

### 3.1 Estructura del código

**Firmware.** C++ con Arduino sobre PlatformIO (`esp32doit-devkit-v1`). Bibliotecas fijadas en [`platformio.ini`](../platformio.ini): ESP32Servo 1.1.2, PubSubClient 2.8, ArduinoJson 6.21.5 y WiFiManager en el commit `d82d0a1`. Una clase por responsabilidad, con la declaración en `include/` y la implementación en `src/`.

| Archivo | Responsabilidad | Cambio en el Proyecto Final |
|---|---|---|
| [`src/main.cpp`](../src/main.cpp) | `setup()` / `loop()`, comandos Serial | Integra `AutomaticBarrier`, E3 para la Serial y los comandos `WIFI_*` |
| [`include/AutomaticBarrier.h`](../include/AutomaticBarrier.h) | E3, E5, E6 (2.6) | Nuevo |
| [`src/WifiProvisioning.cpp`](../src/WifiProvisioning.cpp) | Portal cautivo y perfil de red (3.2) | Nuevo |
| [`src/AwsIoTManager.cpp`](../src/AwsIoTManager.cpp) | Tarea de red: WiFi, NTP, MQTT/TLS, Shadow, cuota y órdenes | Usa `WifiProvisioning`; `applyPending()` recibe el estado de la entrada (E3) |
| [`src/Parking.cpp`](../src/Parking.cpp) | IR, antirrebote, conteos, LEDs y modo (E1, E2) | Agrega `hasConfirmedFreeSlot()` |
| [`src/BarrierServo.cpp`](../src/BarrierServo.cpp) | Servo SG90 y posición estimada | Agrega las trazas `SERVO inicio` y `SERVO fin_estimado` con `t_ms` (PNF-04) |
| [`src/UltrasonicSensor.cpp`](../src/UltrasonicSensor.cpp), [`src/ParkingDisplay.cpp`](../src/ParkingDisplay.cpp) | HC-SR04 y LCD | Sin cambios |
| [`src/HistoryPublisher.cpp`](../src/HistoryPublisher.cpp), [`include/ShadowBudget.h`](../include/ShadowBudget.h) | Histórico y cuota del Shadow | Sin cambios de lógica |
| [`include/SerialCommands.h`](../include/SerialCommands.h) | Analizador de comandos sin memoria dinámica | Agrega `WIFI_CONFIG`, `WIFI_STATUS` y `WIFI_RESET CONFIRM` |
| [`include/config.example.h`](../include/config.example.h), [`include/secrets.example.h`](../include/secrets.example.h) | Plantillas sin secretos | `secrets.example.h` agrega `WIFI_CONFIG_AP_PASSWORD` vacía |

**Fragmentos clave.**
- **Una sola versión de cada regla.** E2 es una sola expresión, [`openingBlocked()`](../include/Parking.h#L15), que usan la orden remota ([`applyPending()`](../src/AwsIoTManager.cpp#L44)), la Serial ([`main.cpp`](../src/main.cpp#L93)), la apertura automática ([`AutomaticBarrier.h`](../include/AutomaticBarrier.h#L97)), la LCD y `reported.bloqueo_apertura`. E3 usa siempre [`entranceClear()`](../include/AutomaticBarrier.h#L44).
- **Muestreo del HC-SR04.** `AutomaticBarrier::sample()` corre una vez por medición nueva, no en cada vuelta de `loop()` ([`main.cpp`](../src/main.cpp#L147-L152)): "3 lecturas" son 3 mediciones reales.
- **Prioridad de órdenes.** En cada vuelta se aplica primero la configuración remota, después la orden Serial y al final la lógica automática, que recibe `explicitOrder` para no deshacer una orden de una persona ([`main.cpp`](../src/main.cpp#L161-L171)).
- **Sin bloqueos de la lógica local.** `loop()` publica su instantánea con `xQueueOverwrite` y nunca espera a la red; WiFiManager corre en modo no bloqueante dentro de la tarea `smartpark-aws` ([`AwsIoTManager::begin()`](../src/AwsIoTManager.cpp#L22-L27)).

**Buenas prácticas.**
- Las constantes de pines, tiempos y límites están en `config.h`, con `static_assert` que impiden compilar valores incoherentes ([`config.example.h`](../include/config.example.h#L89-L116)).
- El analizador de comandos no usa `String` ni memoria dinámica ([`SerialCommands.h`](../include/SerialCommands.h#L5)).
- Las pruebas host compilan con `-Wall -Wextra -Werror -pedantic` ([`run_host_tests.sh`](../test/run_host_tests.sh#L6)): un aviso del compilador hace fallar PA-02.
- Las clases dependen de interfaces mínimas (`AutomaticBarrier` no conoce MQTT; `WifiProvisioning` no conoce el Shadow), lo que permite probarlas con dobles (4.5).

**Lambdas (Python 3.13, separadas por responsabilidad).**

| Paquete | Archivos | Responsabilidad |
|---|---|---|
| `SmartParkAlexaBackend` | [`lambda_function.py`](../lambda/lambda_function.py), [`handlers/`](../lambda/handlers/), [`services/`](../lambda/services/) | Validación del sobre de Alexa, intents, Shadow y vinculación |
| `SmartParkHistoryProcessor` | [`history_lambda_function.py`](../lambda/history_lambda_function.py) | Validación y `PutItem` condicional |
| `SmartParkPairingAdmin` | [`admin_lambda_function.py`](../lambda/admin_lambda_function.py), [`administration/`](../lambda/administration/) | Generación del PIN |

- Un dato ausente se distingue de uno desactualizado (más de 180 s): [`get_reported_fields`](../lambda/services/shadow_service.py#L41-L88).
- Los límites del antirrebote (50–1000 ms) están junto a una nota que pide mantenerlos iguales a los del firmware ([`shadow_service.py`](../lambda/services/shadow_service.py#L12-L14)).
- Cada llamada a AWS tiene un solo intento, con 0,5 s de conexión y 1 s de lectura ([`runtime.py`](../lambda/services/runtime.py#L41)).

### 3.2 Portal cautivo (WiFiManager)

| Aspecto | Implementación |
|---|---|
| Biblioteca | WiFiManager `tzapu`, commit `d82d0a1`, fijado en [`platformio.ini`](../platformio.ini#L15) |
| Modo | No bloqueante (`setConfigPortalBlocking(false)`) y procesado solo en la tarea de red ([`step()`](../src/WifiProvisioning.cpp#L115-L125)): IR, LCD y servo siguen funcionando |
| Punto de acceso | `SmartPark-Config` con WPA2. La clave es `WIFI_CONFIG_AP_PASSWORD` (8–63 caracteres), en `secrets.h` local; sin ella el portal no se abre ([`openPortal()`](../src/WifiProvisioning.cpp#L72-L85)) |
| Superficie del portal | Menú reducido a `wifi` y `exit`; `/restart`, `/erase`, `/update` y `/u` responden 403; la contraseña no se muestra ([`begin()`](../src/WifiProvisioning.cpp#L25-L41)) |
| Persistencia | Un único registro `profile` (SSID de 33 B y clave de 65 B) en el espacio NVS `smartpark-wifi` ([`begin()`](../src/WifiProvisioning.cpp#L44-L50)); `WiFi.persistent(false)` evita la copia propia del controlador |
| Validación | El perfil se guarda solo si la red se conectó y tiene IP ([`saveConnectedProfile()`](../src/WifiProvisioning.cpp#L99-L113)) |
| Tiempos | Asociación 15 s, portal 180 s, reintento 30 s y prueba de la red elegida 10 s ([`WifiProvisioning.cpp`](../src/WifiProvisioning.cpp#L10-L12), [L32](../src/WifiProvisioning.cpp#L32)) |
| Reapertura | `WIFI_CONFIG` y `WIFI_RESET CONFIRM` por Serial ([`main.cpp`](../src/main.cpp#L117-L119)); la tarea de red cierra la sesión MQTT antes de abrir el portal ([`networkStep()`](../src/AwsIoTManager.cpp#L189-L198)) |
| Parámetros propios | Ninguno: la vinculación ya usa el PIN temporal (RF7), y el endpoint y los certificados no deben poder cambiarse desde una página HTTP dentro del AP |

Pruebas host del portal con dobles de WiFiManager y NVS: [`test/host/test_aws.cpp`](../test/host/test_aws.cpp) (PA-02).

### 3.3 Configuraciones de AWS y permisos

Las plantillas usan los marcadores `<REGION>` / `<ACCOUNT_ID>` ([`aws/history/`](../aws/history/)) o `REEMPLAZAR_ACCOUNT_ID` ([`lambda/iam/`](../lambda/iam/), [`aws-iot-policy.example.json`](aws-iot-policy.example.json)). Los recursos son los de la P4 ([informe de la P4, §3.2](informe-practica-4.md#32-configuraciones-en-aws-y-permisos-asignados)).

| Recurso | Configuración |
|---|---|
| Thing y certificados | `smartpark-grupo9-01`; X.509 y Amazon Root CA 1 en `include/secrets.h`, excluido por [`.gitignore`](../.gitignore) |
| Política del dispositivo | [`aws-iot-policy.example.json`](aws-iot-policy.example.json) (Shadow) + [`device-publish-policy.example.json`](../aws/history/device-publish-policy.example.json) (histórico) |
| Regla | `SmartParkHistoryIngest` (2.10) |
| Lambdas | Python 3.13, x86_64, 128 MB; *timeout* de 10 s en la skill y la administración ([`lambda/README.md`](../lambda/README.md)) |
| Tablas | `SmartParkBindings` (PK `userId`), `SmartParkHistory` ([`table.example.json`](../aws/history/table.example.json)) |
| Roles | Confianza `lambda.amazonaws.com` ([`execution-role-trust.example.json`](../lambda/iam/execution-role-trust.example.json)) y una política por Lambda |

**Mínimo privilegio (O4).** Las plantillas del repositorio definen los permisos de la tabla siguiente, sin `iot:*` ni políticas administradas por AWS. Pero las capturas de la consola de la P4 muestran otra configuración aplicada: la política del dispositivo `SmartParkPolicy` con `Allow` sobre `iot:*` y recurso `*` ([`politica.png`](evidencias/aws-iot/politica.png), creada el 6-Nov-2026), y el rol de `SmartParkAlexaBackend` con `AWSIoTFullAccess` y `AmazonDynamoDBFullAccess` ([`iam-rol.png`](evidencias/aws-iot/iam-rol.png), creado el 7-Nov-2026). No hay evidencia de que las plantillas se hayan aplicado después. Justificación: el sistema y todas las pruebas del Proyecto Final se ejecutaron con esa configuración, y reemplazarla exigía repetirlas; el alcance queda limitado a una cuenta académica con un solo *Thing*. Recomendación en 8.

| Principal | Permiso | Alcance |
|---|---|---|
| Certificado del ESP32 | `iot:Connect`; `iot:Publish` en `shadow/get`, `shadow/update` y `smartpark/${iot:Connection.Thing.ThingName}/history/v1`; `iot:Subscribe` / `iot:Receive` en sus 5 tópicos de respuesta | Solo su `clientId` y sus tópicos |
| Regla | `lambda:InvokeFunction` con `SourceArn` y `SourceAccount` | Solo esa regla invoca el procesador |
| `SmartParkHistoryProcessor` | `dynamodb:PutItem`; `logs:CreateLogStream`, `logs:PutLogEvents` | Una tabla y su grupo de logs |
| `SmartParkAlexaBackend` | `dynamodb:Get/Put/Delete/UpdateItem` con `dynamodb:LeadingKeys`; `iot:DescribeThing`, `iot:GetThingShadow`, `iot:UpdateThingShadow`; `iot:DescribeEndpoint` | `SmartParkBindings` por prefijo; el Thing autorizado. `DescribeEndpoint` no admite ARN de recurso (único `*`) |
| `SmartParkPairingAdmin` | `dynamodb:PutItem` con `LeadingKeys` `PAIR#*`, `PAIRUSER#*`; `iot:DescribeThing` | Solo registros de PIN |
| Perfil de los reportes | `dynamodb:DescribeTable`, `dynamodb:Query` (documentado en el [README de Power BI](../reports/powerbi/README.md); sin plantilla IAM versionada) | `table/SmartParkHistory`, sin escritura (3.5) |

**Secretos.** `secrets.h` y `config.h` están en `.gitignore`. Revisión del 10-Dic-2026: `git ls-files` no incluye archivos `.pem`, `.key`, `.crt`, `.env`, `include/secrets.h` ni `include/config.h`. El único `secrets.h` versionado es el doble de pruebas [`test/host/aws_fakes/secrets.h`](../test/host/aws_fakes/secrets.h), con marcadores, y la plantilla [`secrets.example.h`](../include/secrets.example.h) tiene los bloques PEM vacíos. Las capturas de consola de [`aws-iot/`](evidencias/aws-iot/) tenían copias sin enmascarar con el ID de la cuenta, el usuario IAM y los ARN; el 10-Dic-2026 se reemplazaron por sus versiones enmascaradas (`-publica.png`), con el mismo nombre de archivo. Las versiones anteriores siguen en el historial de Git. Lo único que queda en el árbol es el endpoint de la plantilla (O13, abajo).

**Endpoint en la plantilla (O13).** [`config.example.h`](../include/config.example.h#L16) contiene el endpoint real de AWS IoT de la cuenta. En la importación de la P4 (`cfdb73e`) había un marcador, y el endpoint real volvió con `e76d5`. No es una credencial: la conexión MQTT exige el certificado X.509 y la clave privada del dispositivo, que no están en el repositorio. Aun así, expone el identificador de la cuenta y del servicio, y se recomienda reemplazarlo por un marcador (8).

### 3.4 Configuraciones de Alexa

| Elemento | Valor |
|---|---|
| Idioma e invocación | Spanish (US) `es-US`, `parqueo inteligente` |
| Modelo | [`es-US.smartpark-v2.final.json`](../alexa/es-US.smartpark-v2.final.json) (16 intents propios y 4 de Amazon); se importa en **Build → JSON Editor** |
| Endpoint | ARN de `SmartParkAlexaBackend` en `us-east-1` (no se versiona) |
| Verificación | Disparador Alexa Skills Kit con Skill ID y comprobación de `ALEXA_SKILL_ID` en el código ([`lambda_function.py`](../lambda/lambda_function.py#L38-L41)) |
| Prueba | **Test → Development** en el simulador |

Configuración de la consola igual a la P4 ([`alexa-practica-4.md`](alexa-practica-4.md)). El código de O1 y A4 entró en `main` el 9-Dic-2026 a las 20:45 ([`1cb9985`](https://github.com/ciriarte-dev/smartpark-iot-final-project/commit/1cb9985)); el [`lambda/README.md`](../lambda/README.md) documenta su despliegue, pero el repositorio no tiene una captura de la consola que lo registre.

### 3.5 Reportes: herramienta, acceso a datos y permisos

| Archivo | Contenido |
|---|---|
| [`export_history.py`](../reports/powerbi/export_history.py) | Exportador de `SmartParkHistory` a CSV |
| [`test_export_history.py`](../reports/powerbi/test_export_history.py) | 9 pruebas unitarias del exportador |
| [`powerquery-transformaciones.pq`](../reports/powerbi/powerquery-transformaciones.pq) | Consultas M: tipos, hora local, `bootId` / `seq`, clave `EventUID` |
| [`dax-modelo-smartpark.dax`](../reports/powerbi/dax-modelo-smartpark.dax), [`medidas-smartpark.tmdl`](../reports/powerbi/medidas-smartpark.tmdl), [`relaciones-smartpark.tmdl`](../reports/powerbi/relaciones-smartpark.tmdl) | Tablas DAX, medidas y relaciones 1:* con filtro de dimensión a hecho |
| [`smartpark-theme.json`](../reports/powerbi/smartpark-theme.json) | Tema visual |
| [`SmartPark_Reportes.pbix`](../reports/powerbi/SmartPark_Reportes.pbix), [`SmartPark_Reportes.pdf`](../reports/powerbi/SmartPark_Reportes.pdf) | Reporte y su exportación. Versión final de Isabella Montes: `.pbix` con 1003 eventos y filtro `capacidad = 4` (`80dd238`) y PDF con esos datos (`43d1933`). Antes, `42809a0` fijó el orden de páginas, el mapa de calor, las últimas 8 estancias y los filtros "Dispositivo (Thing)" y "Rango de fechas" |
| [`modelo-y-tablas-powerbi.md`](../reports/powerbi/modelo-y-tablas-powerbi.md), [`diccionario.md`](../reports/powerbi/diccionario.md) | Modelo, páginas y diccionario de campos |

**Exportador** ([`read_dynamodb()`](../reports/powerbi/export_history.py#L73-L98)):
1. **Esquema:** `DescribeTable` verifica que la clave sea `thingName` + `eventKey`; si no coincide, se detiene en lugar de leer con `Scan`.
2. **Lectura:** `Query` con `thingName = :thing AND eventKey BETWEEN :start AND :end`, paginado con `LastEvaluatedKey` ([`read_pages()`](../reports/powerbi/export_history.py#L100-L108)).
3. **Limpieza:** normaliza tipos, quita duplicados por `(thingName, eventId)` y reemplaza los CSV solo al terminar de leer ([`write_export()`](../reports/powerbi/export_history.py#L282)).
4. **Credenciales:** un perfil local de AWS (`--profile`), nunca claves en el código ([L299](../reports/powerbi/export_history.py#L299)). Los CSV quedan en `reports/powerbi/data/`, excluido por `.gitignore`.

**Entrada desde la consola** (camino resaltado del diagrama 16, 2.13). Con `--evidence`, el mismo script lee una exportación CSV de la consola de DynamoDB ([`read_evidence()`](../reports/powerbi/export_history.py#L110)) y aplica la misma limpieza. Así se generaron los datos del reporte final: `results-3.csv`, 1005 filas leídas y 1003 eventos válidos ([README de Power BI](../reports/powerbi/README.md), commit [`4fde468`](https://github.com/ciriarte-dev/smartpark-iot-final-project/commit/4fde468), Henry). El resumen agrega el desglose por capacidad, tipo, origen y campos vacíos ([`dataset_profile()`](../reports/powerbi/export_history.py#L243-L279)).

**Permisos.** El perfil previsto solo tiene `dynamodb:DescribeTable` y `dynamodb:Query` sobre `SmartParkHistory`; `Scan` exige `--allow-scan` y ese permiso. Power BI lee CSV locales: no tiene credenciales de AWS ni puede escribir en las tablas o en el Shadow. Los datos finales vinieron del CSV de la consola, así que la lectura con el perfil y el rechazo de una escritura quedan sin comprobar en vivo (PF-08); la lectura por `Query` se verifica con PA-03.

**Dependencia en Windows.** `export_history.py` usa `zoneinfo` para la hora de Bolivia ([L13](../reports/powerbi/export_history.py#L13)). Windows no trae la base de zonas IANA y [`requirements.txt`](../reports/powerbi/requirements.txt) solo instala `boto3`: hace falta `pip install tzdata` (D2).

**Frecuencia de actualización.** Una exportación diaria y una más antes de cada revisión o demo (RNF14), con Power BI Desktop sin licencia de pago (5.7).

## 4. Pruebas y Validaciones

### 4.1 Plan de pruebas

Se conservan seis pruebas de la P4 que cumplieron y prueban componentes que no cambiaron, y se agregan ocho para lo nuevo del Proyecto Final. Los resultados heredados salen del [informe entregado de la P4](https://github.com/ciriarte-dev/smartpark-iot-practice-4-aws-alexa/blob/49b544f/docs/informe-practica-4.md) (sesión del 22-Nov-2026); su evidencia está en [`evidencias/pruebas/`](evidencias/pruebas/). Las heredadas se renumeran: la columna "ID P4" da la equivalencia.

| ID | Origen | ID P4 | Prueba | Requisitos | Rep. | Evidencia |
|---|---|---|---|---|---|---|
| PF-01 | Heredada de la P4 (22-Nov-2026) | PF-01 | Lectura del HC-SR04 y de una plaza; cambio en `reported` | RF1, RF2 | 30 lecturas | [`pruebas/PF-01/`](evidencias/pruebas/PF-01/) |
| PF-02 | Heredada de la P4 (22-Nov-2026) | PF-02 | Barrera y consultas por voz | RF3–RF6 | 6 órdenes, 48 lecturas | [`pruebas/PF-02/`](evidencias/pruebas/PF-02/) |
| PF-03 | Heredada de la P4 (22-Nov-2026) | PF-04 | Almacenamiento del histórico | RF10, RF12 | 86 ítems | [`pruebas/PF-04/`](evidencias/pruebas/PF-04/) |
| PF-04 | Heredada de la P4 (22-Nov-2026) | PF-07 | Plazas, modo y antirrebote por voz | RF14, RF3 | 14 videos | [`pruebas/PF-07/`](evidencias/pruebas/PF-07/) |
| PNF-01 | Heredada de la P4 (22-Nov-2026) | PNF-02 | Exactitud del HC-SR04 | RNF2 | 45 lecturas | [`pruebas/PNF-01/`](evidencias/pruebas/PNF-01/) |
| PNF-02 | Heredada de la P4 (22-Nov-2026) | PNF-04 | IR → LED por cuadros | RNF9 (E1) | 4 ocupaciones | [`pruebas/PNF-04/`](evidencias/pruebas/PNF-04/) |
| PF-05 | Nueva | — | Portal cautivo | RF16 | 4 casos | [`PF-05/`](evidencias/proyecto-final/PF-05/) |
| PF-06 | Nueva | — | Apertura y cierre automáticos | RF13 (E2, E5, E6) | 3 ciclos + lleno | [`PF-06/`](evidencias/proyecto-final/PF-06/) |
| PF-07 | Nueva | — | Cierre bloqueado por E3 | RF13 (E3) | 3 + 3 | [`PF-07/`](evidencias/proyecto-final/PF-07/) |
| PF-08 | Nueva | — | Reportes | RF17, RF18 | 1 | [`PF-08/`](evidencias/proyecto-final/PF-08/) |
| PNF-03 | Nueva | — | Tiempo de configuración de red | RNF13 | 10 | [`PNF-03/`](evidencias/proyecto-final/PNF-03/) |
| PNF-04 | Nueva | — | Respuesta de la lógica automática | RNF9 (E5, E6) | 10 + 10 | [`PNF-04/`](evidencias/proyecto-final/PNF-04/) |
| PNF-05 | Nueva | — | Estabilidad e integridad del periodo | RNF1, RNF7 | ≥ 30 min | [`PNF-05/`](evidencias/proyecto-final/PNF-05/) |
| PNF-06 | Nueva | — | Actualidad de los reportes | RNF14 | 10 | [`PNF-06/`](evidencias/proyecto-final/PNF-06/) |
| PA-01 a PA-03 | Automáticas | — | Compilación, firmware con dobles, Lambdas y exportador (4.5) | Regresión, RNF3, RNF5, RNF10, RNF12 | 1 | — |

**Condiciones (§2.2 del enunciado).**
- Cada tiempo se mide ≥ 10 veces y se informa con media y máximo, en décimas de segundo: video ≥ 30 fps (`pts_time` de cada cuadro) o log serie con la hora del PC (`pio device monitor -f time`) y las trazas `SERVO inicio` / `SERVO fin_estimado` con `t_ms`.
- Todo se mide sobre el objeto físico.
- La integridad del almacenamiento se comprueba por identificador: cada `eventId` (`bootId-seq`) publicado debe estar en `SmartParkHistory`.
- La evidencia de cada prueba nueva se guarda en su carpeta de [`proyecto-final/`](evidencias/proyecto-final/) (`PF-05` a `PF-08`, `PNF-03` a `PNF-06`), cuyo `README.md` describe el resultado y lo que falta.
- Un requisito sin prueba en vivo se declara ⬜ No verificado o 🔬 Verificado con prueba automática en 5.1.

**Aviso: reiniciar el ESP32 antes de PNF-05.** La conexión con AWS se corta a los 60 min conectados acumulados (1.1); los 30 min de PNF-05 deben empezar con el contador en cero.

**Por qué se heredan esas seis pruebas.** Cumplieron en la P4 y el código que prueban no cambió. Se comparó `main` (`b01dd`, 9-Dic) con la P4 (`49b544f`, importada aquí en `cfdb73e`): el modelo de Alexa, `HistoryPublisher` y la Lambda del histórico son idénticos; `UltrasonicSensor.cpp` y `ParkingDisplay.cpp` solo cambian un comentario del `#include`; `Parking.cpp` agrega `hasConfirmedFreeSlot()` sin tocar `update()`. Después, [`1cb9985`](https://github.com/ciriarte-dev/smartpark-iot-final-project/commit/1cb9985) cambió en la skill el formato de las órdenes de barrera (V2), las respuestas del cierre, la bienvenida y la ayuda. Las consultas de sensores, plazas, modo y antirrebote no cambiaron. Por eso PF-02 y PF-04 siguen valiendo para las consultas y el modo; las órdenes V2 y los textos nuevos quedan verificados con PA-02 y PA-03.

**Cobertura de la rúbrica.**

| Elemento | Prueba |
|---|---|
| Frases de la skill | PF-02 y PF-04 (tabla de intents en 4.2); cierre por voz en PF-07; vinculación y cambio de modo con PA-03 |
| Portal cautivo | PF-05, PNF-03 |
| Almacenamiento | PF-03, PNF-05 |
| E1 | PNF-02 |
| E2, E5, E6 | PF-06, PNF-04 |
| E3 | PF-07 |
| E4 | PA-02 |
| Reportes | PF-08, PNF-06 |
| Valores no funcionales | 4.3, 5.1 |

### 4.2 Pruebas funcionales

| ID | Origen | Requisitos | Procedimiento | Rep. | Criterio | Resultado observado | Evidencia | Estado |
|---|---|---|---|---|---|---|---|---|
| PF-01 | Heredada de la P4 (22-Nov-2026) | RF1, RF2 | 10 series de `DISTANCE` con un objeto a 10, 20 y 30 cm; `SLOT1` cubriendo y liberando el IR de la plaza 1 | 30 lecturas; 1 cambio de plaza | Lectura dentro de ±1 cm, detección correcta y cambio de la plaza en `reported` | Error máx 0,5 cm; detección 30/30; plaza 1 → `ocupado` en `update/accepted` | [`pf01.md`](evidencias/pruebas/PF-01/pf01.md), [`pf01.xlsx`](evidencias/pruebas/PF-01/pf01.xlsx), [`pf01-sesion.mp4`](evidencias/pruebas/PF-01/pf01-sesion.mp4), [fotos](evidencias/pruebas/PF-01/), [`shadow-publica.png`](evidencias/aws-iot/shadow-publica.png) | ✅ Cumple |
| PF-02 | Heredada de la P4 (22-Nov-2026) | RF3–RF6 | Abrir y cerrar por voz contrastando `desired`; consultar distancia, vehículo y estado de la barrera; detección a 10, 16, 17 y 18 cm (6 series) | 3 + 3 órdenes; 48 lecturas | Orden → `desired` → movimiento; respuestas coherentes con `reported` | 6/6 órdenes dejaron `desired.barrera` en el valor pedido; 46/48 lecturas coinciden (2 dentro de la histéresis) | [`pf02.md`](evidencias/pruebas/PF-02/pf02.md), [`pf02-voz-desired.xlsx`](evidencias/pruebas/PF-02/pf02-voz-desired.xlsx), 4 videos (tabla de intents) | ✅ Cumple |
| PF-03 | Heredada de la P4 (22-Nov-2026) | RF10, RF12 | `OPEN`/`CLOSE` por Serial y órdenes por voz; exportar `SmartParkHistory` | 38 cambios de barrera | Un ítem por evento, con los 9 atributos y el origen | 86 ítems únicos con los 9 atributos; 38 `barrier_changed`: 31 `legado` (voz V1) y 7 `edge` | [`historial-barrera.csv`](evidencias/pruebas/PF-04/historial-barrera.csv), [`historial-muestra.csv`](evidencias/pruebas/PF-04/historial-muestra.csv), [`Abrir-CerrarPorTerminal.mp4`](evidencias/pruebas/PF-04/Abrir-CerrarPorTerminal.mp4) | ✅ Cumple RF10 y RF12 |
| PF-04 | Heredada de la P4 (22-Nov-2026) | RF14, RF3 | Consultar plazas, plaza 2, modo y antirrebote; ajustar a 200 y 120 ms; pedir 1001 ms; ayuda, cancelar y detener | 14 videos | Respuestas iguales a `reported`; 1001 ms rechazado sin escribir el Shadow | Todas las respuestas coinciden con `reported` y con los LEDs; 200 y 120 ms solicitados; 1001 ms rechazado | [`PF-07/README.md`](evidencias/pruebas/PF-07/README.md), 14 videos (tabla de intents) | ✅ Cumple |
| PF-05 | Nueva | RF16 | `WIFI_RESET CONFIRM` → `SmartPark-Config` desde el celular → elegir la red y guardar; repetir con una clave incorrecta; reiniciar el ESP32; reabrir con `WIFI_CONFIG` | 1 por caso (4 casos) | Solo se guarda la red válida; con clave incorrecta el portal sigue abierto y se conserva el perfil anterior; tras reiniciar se reconecta solo; la reapertura funciona sin reprogramar | Portal abierto desde un iPhone en `192.168.4.1` y formulario enviado (*Saving Credentials*). Clave incorrecta: retorno al formulario con *Not connected*, sin confirmar la causa ni el perfil conservado. Persistencia y reapertura sin evidencia | 7 capturas en [`PF-05/`](evidencias/proyecto-final/PF-05/) | ⚠️ Cumple parcialmente (1 de 4 casos) |
| PF-06 | Nueva | RF13 (E2, E5, E6) | En `automatico` con plazas libres: objeto a < 15 cm del HC-SR04 → abre; retirarlo → cierra. Con las 4 plazas ocupadas, el objeto no abre (LCD `APERTURA BLOQ.`) | 3 ciclos + 1 caso lleno | Abre solo con plaza libre confirmada; cierra al quedar libre la entrada; movimientos en el histórico con `origin = edge` | 3 aperturas y 3 cierres automáticos sin orden manual visible. Caso lleno (E2) no grabado. Movimientos `edge` sin correlacionar con el histórico | [`video-ciclos.mp4`](evidencias/proyecto-final/PF-06/video-ciclos.mp4) (13,8 s, 4K, 30 fps) | ⚠️ Cumple parcialmente (E5, E6 sí; E2 no) |
| PF-07 | Nueva | RF13 (E3) | Barrera abierta: *"cierra la barrera"* con un objeto en la entrada; repetir sin objeto | 3 + 3 | Con la entrada ocupada no cierra y `ultima_orden.resultado = bloqueada`; con la entrada libre cierra | 3 solicitudes de cierre en el simulador; tras cada una, la barrera sigue arriba con el carrito frente al sensor. 0 de 3 cierres con la entrada libre. `ultima_orden` no capturada | [`video-cierre.mp4`](evidencias/proyecto-final/PF-07/video-cierre.mp4) (35,6 s) | ⚠️ Cumple parcialmente (3 de 6 casos, sin el Shadow) |
| PF-08 | Nueva | RF17, RF18 | `export_history.py` con el perfil de solo lectura → **Actualizar** en Power BI → filtrar por *Thing* y por fechas; buscar los eventos de PF-05 a PF-07; intentar escribir con el perfil | 1 | Aparecen los datos nuevos; los filtros funcionan; el perfil no puede escribir | 1003 eventos reales del 19-Nov al 9-Dic-2026 en las 6 páginas, con los filtros "Dispositivo (Thing)" y "Rango de fechas". Escritura con el perfil no probada (los datos vienen del CSV de la consola) | [`PF-08/`](evidencias/proyecto-final/PF-08/), [capturas](evidencias/proyecto-final/reportes/), [PDF](../reports/powerbi/SmartPark_Reportes.pdf) | ✅ Cumple (datos, filtros, indicadores) · ⬜ escritura denegada |

**PF-05 a PF-07 (Henry, commits del 9-Dic-2026).** El autor de las tres evidencias es Henry (commits [`a327d0e`](https://github.com/ciriarte-dev/smartpark-iot-final-project/commit/a327d0e) y [`d3bb01a`](https://github.com/ciriarte-dev/smartpark-iot-final-project/commit/d3bb01a)). El firmware probado no quedó registrado; el de `main` no cambia desde `fc0aa` (6-Dic-2026). Lo que falta de cada una está en su README y en 4.4.

**PF-05.** El portal `SmartPark-Config` se abrió desde un iPhone en `192.168.4.1`. Se eligió una red, se envió el formulario y apareció *Saving Credentials* (capturas 01 a 03). Con una segunda red, el portal volvió al formulario con *Not connected* (04 a 06), pero nada confirma que la causa fuera una clave incorrecta ni que el ESP32 conservara el perfil anterior. La captura 07 muestra `SmartPark-Config` entre las redes conocidas del **iPhone**, no la persistencia en el ESP32. Una captura del monitor Serial del mismo día, transcrita en el README, mostró `AWS WiFi=conectado MQTT/TLS=conectado` y `reconexiones=2`, pero no identifica la red ni la vincula con un intento del portal.

<img src="evidencias/proyecto-final/PF-05/01-portal-cautivo.png" alt="Portal WiFiManager de SmartPark-Config en el iPhone" width="260"> <img src="evidencias/proyecto-final/PF-05/02-redes-y-configuracion-wifi.png" alt="Formulario de red con SSID y clave enmascarados" width="260"> <img src="evidencias/proyecto-final/PF-05/03-intento-conexion.png" alt="Saving Credentials tras enviar el formulario" width="260">

*PF-05: portal en `192.168.4.1`, formulario de la red y mensaje de guardado (capturas 01 a 03 de Henry, commit `a327d0e`; SSID y claves enmascarados).*

**PF-06.** En [`video-ciclos.mp4`](evidencias/proyecto-final/PF-06/video-ciclos.mp4) se ven 3 ciclos completos: el carrito se acerca al HC-SR04, el brazo sube sin orden manual visible y baja cuando el carrito pasa. Los tiempos de cada ciclo se midieron cuadro a cuadro en PNF-04. Faltan el caso con las cuatro plazas ocupadas (`APERTURA BLOQ.`), el log Serial que atribuya los movimientos al firmware y la correlación con los `barrier_changed` de origen `edge` del histórico.

<img src="evidencias/proyecto-final/PF-06/cuadro-1.jpg" alt="Carrito acercándose con la barrera abajo" width="260"> <img src="evidencias/proyecto-final/PF-06/cuadro-2.jpg" alt="Barrera arriba con el carrito frente al HC-SR04" width="260"> <img src="evidencias/proyecto-final/PF-06/cuadro-3.jpg" alt="Barrera abajo después de que pasa el carrito" width="260">

*PF-06: barrera abajo con el carrito llegando (0,3 s), barrera arriba con el carrito frente al sensor (1,8 s) y barrera abajo de nuevo (3,4 s). Cuadros de `video-ciclos.mp4`, grabado por Henry (commit `d3bb01a`); extraídos por Carlos (`27ecff3`).*

**PF-07.** En [`video-cierre.mp4`](evidencias/proyecto-final/PF-07/video-cierre.mp4) el simulador muestra 3 veces la orden *"baja"* y la respuesta *"Solicité cerrar la barrera"*. Al volver la cámara a la maqueta, la barrera sigue arriba con el carrito frente al sensor. Mientras la cámara apunta al simulador la barrera queda fuera de cuadro, y no hay captura de `ultima_orden.resultado = bloqueada`. No se grabaron los 3 cierres con la entrada libre. El video se subió el 9-Dic a las 20:08 (`d3bb01a`), antes de que [`1cb9985`](https://github.com/ciriarte-dev/smartpark-iot-final-project/commit/1cb9985) (20:45) agregara las respuestas que explican el bloqueo (2.12), así que no prueba A4. El cuadro del simulador lo confirma: muestra la bienvenida anterior (*"Bienvenido a parqueo inteligente. Puedes decir abrir…"*) y la respuesta de cierre sin resultado (*"Solicité cerrar la barrera. Puedes consultar su estado…"*).

<img src="evidencias/proyecto-final/PF-07/cuadro-1.jpg" alt="Simulador de Alexa con la orden baja y la respuesta Solicité cerrar la barrera" width="200"> <img src="evidencias/proyecto-final/PF-07/cuadro-2.jpg" alt="Barrera arriba con el carrito en la entrada" width="420">

*PF-07: el simulador con «baja» y las respuestas anteriores a `1cb9985` (8,0 s), y la barrera arriba con el carrito en la entrada (12,0 s). Cuadros de `video-cierre.mp4`, grabado por Henry (commit `d3bb01a`); extraídos por Carlos (`27ecff3`).*

**PF-08 (Isabella y Henry, 10-Dic-2026).** El reporte final ([`80dd238`](https://github.com/ciriarte-dev/smartpark-iot-final-project/commit/80dd238), [`43d1933`](https://github.com/ciriarte-dev/smartpark-iot-final-project/commit/43d1933), capturas en [`1cfeca8`](https://github.com/ciriarte-dev/smartpark-iot-final-project/commit/1cfeca8) y [`861d6a3`](https://github.com/ciriarte-dev/smartpark-iot-final-project/commit/861d6a3)) usa `results-3.csv`, exportado desde la consola de DynamoDB y procesado con `export_history.py --evidence` ([`4fde468`](https://github.com/ciriarte-dev/smartpark-iot-final-project/commit/4fde468)):

- **Datos:** 1005 filas leídas, 0 duplicados, 0 inválidos y 2 publicaciones manuales excluidas (`prueba-slot1-001`, `prueba-mqtt-slot2-001`), con 1003 eventos válidos de un *Thing*. El primero es del 19-Nov-2026 a las 16:32 y el último del 9-Dic-2026 a las 20:52 (hora de Bolivia). Incluyen los 84 eventos de la P4.
- **Totales:** 87 muestras, 678 transiciones de plaza, 98 aperturas y 94 cierres. El 20,4 % de las aperturas son de Alexa (formato V1, origen `legado`).
- **Filtros:** "Dispositivo (Thing)" y "Rango de fechas" en las 6 páginas.
- **Origen `voz`:** no hay eventos con ese origen. O1 entró en `main` el 9-Dic a las 20:45, al final del periodo (último evento a las 20:52), así que las órdenes de voz del periodo usaron el formato V1 y quedaron como `legado`.
- **Sin comprobar:** la lectura con el perfil de solo lectura y el rechazo de una escritura (no hay `put-item-denegado.txt`). Tampoco se correlacionaron los eventos con los intentos de PF-05 a PF-07.

Los indicadores de cada página están en 5.4.

**PF-01.** Las 30 lecturas tienen un error máximo de 0,5 cm y la detección es correcta en 30/30 (`true` a 10 cm, `false` a 20 y 30 cm). La captura del Shadow muestra `distancia_cm`, `vehiculo_detectado` y `barrera` en `reported`; la hoja anota el cambio de la plaza 1 en `update/accepted` a las 19:24:41. *Código:* `UltrasonicSensor` y `Parking::update()` sin cambios desde la P4.

<img src="evidencias/pruebas/PF-01/pf01-10cm.jpeg" alt="Objeto a 10 cm del HC-SR04" width="300"> <img src="evidencias/pruebas/PF-01/pf01-10cmResultado.jpeg" alt="Lectura de 9,9 cm en el monitor serie" width="300">

*PF-01: objeto a 10 cm y lectura de 9,9 cm con `Vehiculo detectado: SI`.*

**PF-02.** Las 3 aperturas y los 3 cierres por voz dejaron `desired.barrera` en el valor pedido (6/6). En la detección coinciden 46 de 48 lecturas: las 2 discrepancias son "No" a 17 cm, dentro de la histéresis de 15–18 cm, donde el firmware conserva el estado anterior; a 10 y 18 cm coinciden 24/24. *Código:* consultas (`sensor_handlers.py`, `get_reported_fields`) y regla de apertura (E2) sin cambios. **Alcance:** el resultado vale para la apertura y las consultas. El cierre por voz ahora depende de E3 y se prueba en PF-07; el formato V2 de las órdenes (O1) se verifica con PA-02 y PA-03.

**PF-03.** Las exportaciones tienen 38 `barrier_changed` (31 `legado`, 7 `edge`), 40 `occupancy_changed` y 8 `sample`; deduplicadas por `eventKey`, quedan 86 ítems únicos, todos con `thingName`, `eventKey`, `eventId`, `occurredAt`, `receivedAt`, `eventType`, `origin`, `schemaVersion` y `data`. La voz figura como `legado` porque en la P4 la skill escribía V1; los datos del Proyecto Final tampoco tienen eventos `voz`, porque O1 llegó al final del periodo (PF-08). RF11 (validación y descarte) queda con PA-03. *Código:* `HistoryPublisher` y `SmartParkHistoryProcessor` sin cambios.

**PF-04.** Alexa respondió cada consulta con el valor de `reported`, coherente con los LEDs (4 de 4 disponibles; plaza 2 ocupada con su LED rojo). Los ajustes a 200 y 120 ms se solicitaron; 1001 ms se rechazó en la Lambda sin escribir el Shadow. Matiz: en `Antirrebote120ms-2.mp4`, la frase enviada tras el rechazo sin reabrir la skill la atendió otra skill de Alexa (*"¿A qué hora quieres la alarma?"*). *Código:* `parking_handlers.py`, `set_mode` / `set_debounce` y `applyDesired()` sin cambios.

**Intents probados en PF-02 y PF-04** (frase y respuesta leídas en el chat del simulador; cuadro / s del video):

| Intent | Prueba | Frase | Respuesta observada | Video |
|---|---|---|---|---|
| `AbrirBarreraIntent`, `CerrarBarreraIntent` | PF-02 | *"abrir"*, *"baja"* | *"Solicité abrir / cerrar la barrera. Puedes consultar su estado…"* (#595 / 20,135) | [`Abrir-Cerrar.mp4`](evidencias/pruebas/PF-02/Abrir-Cerrar.mp4) |
| `ConsultarDistanciaIntent` | PF-02 | *"consultar distancia"* | *"La última distancia reportada es de 8,5 centímetros."* | [`ConsultarDistancia.mp4`](evidencias/pruebas/PF-02/ConsultarDistancia.mp4) |
| `ConsultarVehiculoIntent` | PF-02 | *"hay un auto en la entrada"* | *"El último reporte indica que hay un vehículo esperando."* (#107 / 3,567) | [`AutoEsperando.mp4`](evidencias/pruebas/PF-02/AutoEsperando.mp4) |
| `EstadoBarreraIntent` | PF-02 | *"consultar estado"* | *"Según el último estado reportado, la barrera está abierta."* | [`ConsultarEstado.mp4`](evidencias/pruebas/PF-02/ConsultarEstado.mp4) |
| `ConsultarDisponiblesIntent`, `ConsultarOcupadosIntent` | PF-04 | *"cuántos espacios hay disponibles"*, *"cantidad de espacios ocupados"* | *"…4 espacios disponibles de 4."* (#75 / 2,500), *"…0 espacios ocupados de 4."* (#122 / 5,082) | [`EspaciosDisponibles.mp4`](evidencias/pruebas/PF-07/EspaciosDisponibles.mp4), [`EspaciosOcupados.mp4`](evidencias/pruebas/PF-07/EspaciosOcupados.mp4) |
| `ConsultarEstacionamientoIntent` | PF-04 | *"está libre la plaza dos"* | *"Según el último reporte, el estacionamiento 2 está ocupado."* (#144 / 5,999) | [`Plaza2Ocupada-1.mp4`](evidencias/pruebas/PF-07/Plaza2Ocupada-1.mp4) |
| `ConsultarModoIntent` | PF-04 | *"en qué modo está el parqueo"* | *"El último modo reportado es automático."* (#290 / 9,700) | [`ConsultaModoParqueo.mp4`](evidencias/pruebas/PF-07/ConsultaModoParqueo.mp4) |
| `ConsultarAntirreboteIntent` | PF-04 | *"consulta el antirrebote"* | *"El antirrebote reportado es de 120 milisegundos."* (#231 / 7,700) | [`ConsultaAntirrebote.mp4`](evidencias/pruebas/PF-07/ConsultaAntirrebote.mp4) |
| `CambiarAntirreboteIntent` | PF-04 | *"ajusta el antirrebote a doscientos / ciento veinte / mil uno milisegundos"* | *"Solicité 200…"* (#191 / 6,397), *"Solicité 120…"* (#286 / 9,567), *"Dime un valor entero entre 50 y 1000 milisegundos."* (#151 / 5,033) | [`Antirrebote200ms.mp4`](evidencias/pruebas/PF-07/Antirrebote200ms.mp4), [`Antirrebote120ms.mp4`](evidencias/pruebas/PF-07/Antirrebote120ms.mp4), [`Antirrebote1001ms.mp4`](evidencias/pruebas/PF-07/Antirrebote1001ms.mp4) |
| `AMAZON.HelpIntent`, `CancelIntent`, `StopIntent` | PF-04 | *"ayuda"*, *"cancela"*, *"detener"* | *"Dentro de SmartPark puedes decir abrir, cerrar…"* (#281 / 9,373; texto anterior a `1cb9985`), *"Hasta luego."* (#161 / 5,400) | [`Ayuda.mp4`](evidencias/pruebas/PF-07/Ayuda.mp4), [`Cancelar.mp4`](evidencias/pruebas/PF-07/Cancelar.mp4), [`Detener.mp4`](evidencias/pruebas/PF-07/Detener.mp4) |

Los intents de vinculación (`VincularParqueoIntent`, `CambiarVinculacionIntent`, `DesvincularParqueoIntent`) y de cambio de modo (`ActivarModoAutomaticoIntent`, `ActivarModoManualIntent`) se verifican con PA-03. `AMAZON.NavigateHomeIntent` no tiene frases propias.

### 4.3 Pruebas no funcionales

| ID | Origen | RNF | Procedimiento | Rep. | Media | Máximo | Criterio | Evidencia | Estado |
|---|---|---|---|---|---|---|---|---|---|
| PNF-01 | Heredada de la P4 (22-Nov-2026) | RNF2 | 10 series de `DISTANCE` a 10, 20 y 30 cm (`pf01.xlsx`) + 5 lecturas por distancia (hoja de la sesión) | 45 | Error 0,24 cm | Error 1,0 cm (20 cm) | ≤ 1 cm | [`pf01.md`](evidencias/pruebas/PF-01/pf01.md), [`registro-no-funcionales.md`](evidencias/pruebas/PNF-01/registro-no-funcionales.md) | ✅ Cumple |
| PNF-02 | Heredada de la P4 (22-Nov-2026) | RNF9 (E1) | Cubrir un IR y medir hasta el cambio del LED, cuadro a cuadro en `pf01-sesion.mp4` | 4 ocupaciones (+1 liberación) | 0,133 s | 0,167 s (± 0,033 s) | ≤ 0,3 s | [`mediciones.csv`](evidencias/pruebas/PNF-04/mediciones.csv), [`cuadros/`](evidencias/pruebas/PNF-04/cuadros/) | ✅ Cumple |
| PNF-03 | Nueva | RNF13 | Desde "Guardar" en el portal hasta `AWS MQTT/TLS conectado` | 0 | — | — | máx ≤ 60 s | [`PNF-03/`](evidencias/proyecto-final/PNF-03/) | ⬜ No verificado: sin log Serial ni video con hora |
| PNF-04 | Nueva | RNF9 (E5, E6) | Objeto frente al sensor → barrera abierta; objeto retirado → fin del cierre | 3 + 3 (video de PF-06) | Apertura 1,43 s · cierre 0,98 s | Apertura 1,83 s · cierre 1,17 s (± 0,03 s) | Apertura ≤ 2,7 s; cierre ≤ 1,2 s | [`mediciones.csv`](evidencias/proyecto-final/PNF-04/mediciones.csv), [`PNF-04/`](evidencias/proyecto-final/PNF-04/) | ⚠️ Dentro del criterio con n = 3 (< 10) |
| PNF-05 | Nueva | RNF1, RNF7 | ESP32 recién reiniciado; 30 min de uso normal (incluye PF-06, PF-07 y PNF-04); exportar `SmartParkHistory` y cruzar por `eventId` | RNF1: 0 · RNF7: 15 sesiones de la exportación | — | RNF7: 53,5 % en total; 25,7 %–100 % por sesión | 0 reinicios, 0 bloqueos; integridad ≥ 99 % | [`PNF-05/`](evidencias/proyecto-final/PNF-05/), [`pagina-6.png`](evidencias/proyecto-final/reportes/pagina-6.png) | RNF1 ⬜ No verificado (sin sesión de 30 min) · RNF7 ❌ No cumple (5.3) |
| PNF-06 | Nueva | RNF14 | Desde el `receivedAt` del último evento hasta que se ve en Power BI tras exportar y **Actualizar** | 1 observación | — | ≈ 10 h hasta la exportación | máx ≤ 5 min (demo); ≤ 24 h (diario) | [`PNF-06/`](evidencias/proyecto-final/PNF-06/) | ⬜ No verificado: sin las 10 repeticiones |

**PNF-01.** Error absoluto por distancia (`pf01.xlsx` / hoja de la sesión):

| Referencia (cm) | n | Promedio (cm) | Error máx (cm) | Error medio (cm) |
|---:|---:|---:|---:|---:|
| 10 | 10 + 5 | 9,91 / 9,96 | 0,4 / 0,2 | 0,19 / 0,08 |
| 20 | 10 + 5 | 19,96 / 20,60 | 0,5 / **1,0** | 0,20 / 0,60 |
| 30 | 10 + 5 | 30,00 / 29,86 | 0,5 / 0,5 | 0,20 / 0,26 |

El peor caso (1,0 cm a 20 cm) queda justo en el criterio. *Código:* `UltrasonicSensor` sin cambios desde la P4.

**PNF-02.** Δt = `pts_time(t1) − pts_time(t0)`, con t0 = primer cuadro con el emisor y el receptor tapados y t1 = primer cuadro con el LED cambiado. Ocupaciones: 0,100 · 0,100 · 0,167 · 0,167 s (mediana 0,133 s); liberación complementaria: 0,100 s. Con el criterio de t0 más conservador (primer cuadro con el emisor tapado), el máximo sube a 0,300 s, en el límite de 0,3 s. Son 4 de las 5 ocupaciones planificadas: las otras se descartaron por desenfoque o porque el receptor seguía visible. *Código:* `Parking::update()` y `ParkingDisplay` sin cambios.

![PNF-02: ocupación de la plaza 1, cuadros #144 a #149](evidencias/pruebas/PNF-04/cuadros/o1-plaza1-ocupacion.jpg)

*PNF-02, ocupación O1: el dedo tapa el IR en el cuadro #146 (4,867 s) y el LED rojo se enciende en el #149 (4,967 s): Δt = 0,100 s.*

**PNF-03.** La carpeta no tiene el log Serial ni el video del celular con la hora. PF-05 muestra el guardado de la red, pero sin hora no se puede medir el tiempo hasta `AWS MQTT/TLS conectado`.

**PNF-04 (medición de Carlos sobre el video de Henry, 10-Dic-2026).** No hubo videos propios. Se midieron los 3 ciclos de [`video-ciclos.mp4`](evidencias/proyecto-final/PF-06/video-ciclos.mp4) con [`medir_videos.py`](../tools/medir_videos.py): 414 cuadros a 30 fps constantes, Δt = `pts_time(t1) − pts_time(t0)` y ±1 cuadro (0,033 s).

| Caso | t0 | t1 | Δt por ciclo (s) | Media | Máximo |
|---|---|---|---|---:|---:|
| Apertura (E5) | Carrito frente al HC-SR04 | Brazo vertical | 1,20 · 1,27 · 1,83 | 1,43 s | 1,83 s |
| Cierre (E6) | Carrito fuera del frente del sensor | Brazo horizontal | 0,73 · 1,17 · 1,03 | 0,98 s | 1,17 s |

El video no muestra la distancia: la detección ocurre después de t0 (al cruzar los 15 cm o cuando el sensor deja de ver el carrito y la mano del operador). Por eso cada Δt es una cota superior del tiempo de respuesta. Los dos casos quedan dentro del criterio, el cierre con 0,03 s de margen. Con 3 repeticiones y la cámara en movimiento, el resultado es indicativo y no cumple las 10 repeticiones de §2.2. El brazo hace el recorrido en ≈ 0,2 s, menos que los 700 ms que estima `SERVO_TRAVEL_MS`.

<img src="evidencias/proyecto-final/PNF-04/cuadros-apertura-ciclo1.jpg" alt="Cuadros 45 a 52 del ciclo 1: el brazo sube" width="640">

*PNF-04, ciclo 1: el brazo empieza a subir en el cuadro #46 (1,533 s) y queda vertical en el #52 (1,733 s), que es t1. Cuadros del video de Henry (`d3bb01a`) rotulados con `medir_videos.py` por Carlos (`27ecff3`).*

**PNF-05.** No se registró la sesión de 30 min con el log Serial, así que no hay datos de reinicios, bloqueos ni reconexiones (RNF1). La integridad (RNF7) se midió por identificador sobre la exportación del periodo, con los huecos de `seq` por `bootId` de la página 6: 544 de 1171 `seq` faltan en las 15 sesiones (53,5 %), sin cruce con el log Serial (5.3, F4).

**PNF-06.** No hay las 10 repeticiones. El reporte da una sola observación: el último evento (`2026-12-10 00:52:16` UTC) se procesó con el exportador a las `10:52:47` UTC (página 1). Esas ≈ 10 h cumplen el objetivo diario de 24 h, pero no miden los 5 min de la demo.

### 4.4 Análisis de fallas, correcciones y nueva medición

La guía de diagnóstico sale de las fichas F1–F13 de la P4 (informe entregado, §4.4) y del código:

| Síntoma | Qué revisar | Causa probable |
|---|---|---|
| Reinicio (reaparece `=== SmartPark V2 - ESP32 ===`, [`main.cpp`](../src/main.cpp#L137)) | Hora del banner en el log Serial; el firmware no imprime la causa de reinicio ni el heap (O5) | Caída de tensión (F1 de la P4; el servo sigue en 3V3, O3) o falta de memoria |
| Reconexión de más de 60 s | `AWS: intento fallido n/10; siguiente en … ms` ([L239](../src/AwsIoTManager.cpp#L239)) | Espera del *backoff* (O2) |
| Hueco de `seq` en DynamoDB | `Historico: … cola_llena=…` de `STATUS` ([L135](../src/AwsIoTManager.cpp#L135)); `history_invalid` en CloudWatch ([L119](../lambda/history_lambda_function.py#L119)) | Cola de plazas llena en una ráfaga (F6 de la P4) o evento inválido |
| El portal no aparece | `WiFi: portal no disponible` ([L76](../src/WifiProvisioning.cpp#L76)) | Clave del AP fuera de 8–63 caracteres o NVS no disponible |
| El reporte no muestra datos nuevos | `resumen.json` y hora de la exportación | Exportación no ejecutada; falta `tzdata` en Windows (3.5) |

Fichas de las pruebas nuevas. Ninguna tuvo corrección ni nueva medición antes de la entrega (O12); lo que falta queda en 8.

| Ficha | Prueba | Síntoma | Causa probable | Qué faltó |
|---|---|---|---|---|
| F1 | PF-05, PNF-03 | Solo el caso 1 (apertura del portal) queda demostrado | La sesión se registró con capturas del iPhone, sin log Serial ni hora | `WIFI_STATUS` con IP, `AWS MQTT/TLS conectado` con hora, reinicio sin `WIFI_RESET` y `WIFI_CONFIG` grabado |
| F2 | PF-06 | No hay caso lleno (E2) ni correlación con el histórico | La toma cubre solo los 3 ciclos con plazas libres | Intento con 4 plazas ocupadas y `APERTURA BLOQ.` en la LCD; ítems `barrier_changed` con `origin = edge` del intervalo |
| F3 | PF-07 | 0 de 3 cierres con la entrada libre; sin `ultima_orden` | El video termina con el carrito frente al sensor y no se capturó el Shadow | Retirar el carrito y repetir 3 veces; captura de `ultima_orden.resultado` tras cada orden |
| F4 | PF-08 (página 6), PNF-05 | Faltan 544 de 1171 `seq` en las 15 sesiones de la página 6 (integridad total 53,5 %; 25,7 %–100 % por sesión). Solo 2 sesiones llegan al 100 % (5.3) | Ráfagas de transiciones de prueba (permanencia mediana 1,1 s) frente a una cola de plazas de 16 eventos y una publicación cada 10 s ([`config.example.h`](../include/config.example.h#L119-L120)): un desborde consume `seq` sin publicarlo ([`enqueue()`](../src/HistoryPublisher.cpp#L34-L44)). Una exportación de consola incompleta daría el mismo síntoma | Sesión de PNF-05 con `STATUS` (`cola_llena=`) en el log para separar las dos causas |
| F5 | PF-08 (páginas 1 y 6) | Δ0 = `receivedAt − occurredAt` con mediana de 41,9 s en los 1003 eventos (página 1). En las 15 sesiones de la página 6: media 95,3 s, mediana 91,5 s, máximo 319,7 s y solo 13,7 % ≤ 15 s; ninguna sesión supera el 34,6 % ≤ 15 s | La misma cola: con una publicación cada 10 s, una ráfaga de 16 transiciones tarda ≈ 160 s en vaciarse | Medir con el ritmo de uso de 2.11 (≈ 570 eventos/día) y no con ráfagas manuales |

### 4.5 Pruebas automáticas

| ID | Alcance | Comando | Commit | Resultado | Salida |
|---|---|---|---|---|---|
| PA-01 | Compilación del firmware | `pio run` (después de `pio run -t clean`) | `a9411` | SUCCESS · RAM 15,6 % (51 272 / 327 680 B) · Flash 77,3 % (1 013 401 / 1 310 720 B) | [`pio-run.txt`](evidencias/proyecto-final/pruebas-automaticas/pio-run.txt) |
| PA-02 | Firmware con dobles (incluye portal y barrera automática) + contrato del histórico | `SMARTPARK_HISTORY_PYTHON=… sh test/run_host_tests.sh` | `a9411` | 9/9 suites PASS (8 del firmware + contrato: 14 cargas MQTT del firmware aceptadas por la Lambda) | [`host-tests.txt`](evidencias/proyecto-final/pruebas-automaticas/host-tests.txt) |
| PA-03 | Lambdas y exportador de reportes | `python -m unittest discover -s tests -v` (en `lambda/`, con `AWS_EC2_METADATA_DISABLED=true` y `PYTHONUTF8=1`); `python -m unittest discover -s reports/powerbi -v` | `a9411` | Lambdas 115/115 OK · exportador 9/9 OK | [`lambda-unittest.txt`](evidencias/proyecto-final/pruebas-automaticas/lambda-unittest.txt), [`powerbi-unittest.txt`](evidencias/proyecto-final/pruebas-automaticas/powerbi-unittest.txt) |

- **Entorno:** 2026-12-10, Windows 11, PlatformIO Core 6.2.0, g++ 16.2.0 (MSYS2), Python 3.13.0 en un entorno virtual fuera del repositorio, con `lambda/requirements.txt` y `tzdata` 2026.6. Sin cambios locales en el código; `config.h` y `secrets.h` temporales copiados de las plantillas y borrados al terminar. Cada salida tiene una cabecera con fecha, commit, comando y versiones.
- **Frente a la ejecución anterior** (2026-12-08, `1cdce`): PA-01 da el mismo tamaño de RAM y flash, porque el firmware no cambió. PA-02 sigue en 9/9. Las Lambdas pasan de 108 a 115 pruebas por las de [`1cb9985`](https://github.com/ciriarte-dev/smartpark-iot-final-project/commit/1cb9985) (orden V2 con origen `voz` y vencimiento de 30 s, respuestas del cierre aceptado, bloqueado con y sin vehículo correlacionado, resultados ajenos o vencidos, fallo de la lectura de confirmación, confirmación por `EstadoBarreraIntent` y textos de bienvenida y ayuda). El exportador pasa de 8 a 9 pruebas por el resumen por capacidad de [`4fde468`](https://github.com/ciriarte-dev/smartpark-iot-final-project/commit/4fde468).
- **Frente a la P4:** PA-02 pasa de 6 a 9 suites (barrera automática y portal) y el contrato de 12 a 14 cargas. Las salidas de la P4 están en [`evidencias/pruebas-automaticas/`](evidencias/pruebas-automaticas/).
- **Fallo de entorno:** el 8-Dic el exportador falló sin `tzdata` (3.5); esa salida queda en el historial de Git de `powerbi-unittest.txt`. Esta vez `tzdata` se instaló antes y no hubo fallos.

## 5. Resultados

### 5.1 Matriz de cumplimiento

| Req. | Prueba | Estado | Evidencia |
|---|---|---|---|
| RF1, RF2 | PF-01 | ✅ Cumple (heredada de la P4) | 4.2 |
| RF3–RF6 | PF-02, PF-04, PA-02, PA-03 | ✅ Cumple (heredada de la P4) en las consultas y la apertura. 🔬 Órdenes V2 y respuestas nuevas del cierre (`1cb9985`) | 4.2, [`lambda-unittest.txt`](evidencias/proyecto-final/pruebas-automaticas/lambda-unittest.txt) |
| RF7–RF9 | PA-03 | 🔬 Verificado con prueba automática (PIN de 300 s y 3 intentos, cambio, desvinculación, Thing inexistente) | [`lambda-unittest.txt`](evidencias/proyecto-final/pruebas-automaticas/lambda-unittest.txt) |
| RF10 | PF-03, PF-08 | ✅ Cumple: heredada de la P4 y 1003 eventos guardados del 19-Nov al 9-Dic | 4.2 |
| RF11 | PA-03 | 🔬 Verificado con prueba automática (inválidos y duplicados) | [`lambda-unittest.txt`](evidencias/proyecto-final/pruebas-automaticas/lambda-unittest.txt) |
| RF12 | PF-03, PF-08, PA-03 | ⚠️ Cumple parcialmente: el histórico registra `edge` (78 aperturas, 70 cierres) y `legado` (20 y 24); el origen `voz` no aparece en los datos y queda 🔬 | 4.2, 5.4 |
| RF13: E1 | PNF-02 | ✅ Cumple (heredada de la P4) | 4.3 |
| RF13: E2 | PF-06, PA-02 | ⬜ No verificado en vivo (caso lleno no grabado); 🔬 con PA-02 | 4.2, F2 |
| RF13: E3 | PF-07, PA-02 | ⚠️ Cumple parcialmente: 3 cierres sin ejecutar con el carrito presente; 0 de 3 con la entrada libre; `ultima_orden` sin capturar | 4.2, F3 |
| RF13: E4 | PA-02 | 🔬 Verificado con prueba automática | [`host-tests.txt`](evidencias/proyecto-final/pruebas-automaticas/host-tests.txt) |
| RF13: E5, E6 | PF-06, PNF-04 | ⚠️ Cumple parcialmente: 3 ciclos completos sin orden manual visible (n < 10) | 4.2, 4.3 |
| RF14 | PF-04 | ✅ Cumple (heredada de la P4) | 4.2 |
| RF16 | PF-05, PA-02 | ⚠️ Cumple parcialmente: apertura del portal y envío del formulario; clave incorrecta, persistencia y reapertura sin evidencia (🔬 con PA-02) | 4.2, F1 |
| RF17 | PF-08 | ✅ Cumple: 6 páginas con datos reales, filtros por *Thing* y por fecha, e indicadores | 4.2, 5.4 |
| RF18 | PF-08, PA-03 | ⚠️ Cumple parcialmente: flujo CSV → Power BI documentado y usado con la exportación de la consola (`--evidence`). La lectura con `Query` y el perfil de solo lectura quedan 🔬 | 3.5, 4.2 |
| RF19 | Sección 6 | ⚠️ 1 atendida · 7 atendidas parcialmente · 8 no atendidas · 2 no atendidas y justificadas | Sección 6 |
| RNF1 | PNF-05 | ⬜ No verificado (sin sesión de 30 min registrada) | 4.3 |
| RNF2 | PNF-01 | ✅ Cumple (heredada de la P4) | 4.3 |
| RNF3 | PA-02 | 🔬 Verificado con prueba automática (antirrebote y conteos con dobles) | [`host-tests.txt`](evidencias/proyecto-final/pruebas-automaticas/host-tests.txt) |
| RNF4 | — | ⬜ No verificado (en la P4, ❌ con cronómetro: máx 4 s) | — |
| RNF5 | PA-02 | 🔬 Verificado con prueba automática (periodo, cuota y reserva) | [`host-tests.txt`](evidencias/proyecto-final/pruebas-automaticas/host-tests.txt) |
| RNF6 | — | ⬜ No verificado (PA-02 cubre el *backoff* y el GET al reconectar, no el tiempo) | — |
| RNF7 | PNF-05, PF-08 | ❌ No cumple: medida por identificador (huecos de `seq` por `bootId`) sobre la exportación, 53,5 % en 15 sesiones (544 de 1171 `seq` faltantes); sin cruce con el log Serial | 5.3, F4 |
| RNF8 | PF-08 | ⬜ No verificado con CloudWatch. ❌ El criterio complementario Δ0 ≤ 15 s no se cumple: mediana 41,9 s | 5.2, F5 |
| RNF9: IR → LED | PNF-02 | ✅ Cumple (heredada de la P4) | 4.3 |
| RNF9: E5, E6 | PNF-04 | ⚠️ Dentro del criterio con n = 3: apertura máx 1,83 s; cierre máx 1,17 s | 4.3 |
| RNF10 | PA-02 | 🔬 Verificado con prueba automática (cola, reconexión y desborde del histórico) | [`host-tests.txt`](evidencias/proyecto-final/pruebas-automaticas/host-tests.txt) |
| RNF11 | Cálculo | ✅ Cumple (cálculo) | 5.7 |
| RNF12 | PA-03, revisión | ⚠️ Cumple parcialmente: sin certificados ni claves en el repositorio y plantillas de mínimo privilegio (🔬); el endpoint real sigue en la plantilla (O13) y las capturas de la consola muestran permisos amplios aplicados (O4) | 3.3 |
| RNF13 | PNF-03, PF-05 | ⬜ No verificado (sin tiempos) | 4.3 |
| RNF14 | PNF-06 | ⬜ No verificado: una sola observación de ≈ 10 h hasta la exportación (≤ 24 h), sin las 10 repeticiones | 4.3 |

### 5.2 Resultados no funcionales

| RNF | Objetivo | Medido (media / máximo) | Margen | Estado |
|---|---|---|---|---|
| RNF1 | ≥ 30 min; 0 reinicios, 0 bloqueos | Sin sesión registrada | — | ⬜ |
| RNF2 | ≤ 1 cm | 0,24 / 1,0 cm (P4) | 0 cm | ✅ |
| RNF7 | ≥ 99 % | 53,5 % en total (627 de 1171 `seq`); 25,7 %–100 % por sesión; sin cruce con el log Serial | −45,5 puntos | ❌ |
| RNF8 (complementario) | Δ0 ≤ 15 s | Mediana 41,9 s (1003 eventos); 15 sesiones de la página 6: media 95,3 s, máx 319,7 s, 13,7 % ≤ 15 s | −26,9 s (mediana) | ❌ |
| RNF9 IR → LED | ≤ 0,3 s | 0,133 / 0,167 s (P4) | 0,133 s | ✅ |
| RNF9 E5 (apertura) | ≤ 2,7 s | 1,43 / 1,83 s (n = 3, cota superior) | 0,87 s | ⚠️ |
| RNF9 E6 (cierre) | ≤ 1,2 s | 0,98 / 1,17 s (n = 3, cota superior) | 0,03 s | ⚠️ |
| RNF13 | ≤ 60 s | Sin tiempos | — | ⬜ |
| RNF14 | ≤ 24 h (diario); ≤ 5 min (demo) | 1 observación: ≈ 10 h hasta la exportación | ≈ 14 h (diario) | ⬜ |
| RNF11 | < 0,30 USD/mes | ≈ 0,15 USD/mes (5.7) | ≈ 0,15 USD | ✅ |

### 5.3 Datos almacenados e integridad por identificador

**Método.** La integridad se mide por identificador sobre la exportación del periodo, con los valores de la página 6 del reporte ([`pagina-6.png`](evidencias/proyecto-final/reportes/pagina-6.png), datos de Isabella Montes, commit `861d6a3`). Cada evento lleva `eventId = bootId-seq`, y `seq` empieza en 1 y se asigna al encolar ([`enqueue()`](../src/HistoryPublisher.cpp#L34-L44)). Para cada `bootId`, N es el mayor `seq` recibido y M el número de eventos guardados ([`medidas-smartpark.tmdl`](../reports/powerbi/medidas-smartpark.tmdl#L173-L177)), así que N − M son los `seq` que faltan en la exportación. **No hubo cruce con el log Serial** (PNF-05 no se ejecutó), por lo que no se sabe qué `seq` se publicaron realmente. El visual tiene un filtro aplicado y muestra 15 sesiones con 627 de los 1003 eventos; el total de la última fila se calcula sumando esas 15 filas.

| `bootId` | N (`seq` máximo) | M (eventos en la exportación) | `seq` faltantes (N − M) | M/N | Duración (min) | Δ0 media / máx. (s) |
|---|---:|---:|---:|---:|---:|---|
| `ea7a247b` | 313 | 139 | 174 | 44,4 % | 21,7 | 124,7 / 319,7 |
| `6ec75ae8` | 127 | 81 | 46 | 63,8 % | 18,5 | 87,6 / 267,2 |
| `8833b560` | 97 | 58 | 39 | 59,8 % | 10,0 | 108,7 / 284,3 |
| `4fee19b3` | 165 | 53 | 112 | 32,1 % | 7,1 | 123,1 / 170,5 |
| `44c8d88b` | 52 | 43 | 9 | 82,7 % | 7,3 | 65,6 / 273,2 |
| `39cdb54e` | 50 | 38 | 12 | 76,0 % | 14,9 | 85,2 / 179,1 |
| `374c9016` | 42 | 29 | 13 | 69,0 % | 3,5 | 90,6 / 158,2 |
| `9d449bba` | 55 | 28 | 27 | 50,9 % | 4,6 | 68,1 / 132,3 |
| `92f13203` | 101 | 26 | 75 | 25,7 % | 2,3 | 98,7 / 195,9 |
| `d221b366` | 26 | 26 | 0 | 100,0 % | 10,0 | 26,3 / 67,7 |
| `3deae424` | 45 | 24 | 21 | 53,3 % | 1,5 | 95,0 / 178,5 |
| `a30013c7` | 29 | 22 | 7 | 75,9 % | 1,0 | 79,9 / 160,4 |
| `11fb84fe` | 25 | 21 | 4 | 84,0 % | 0,9 | 76,7 / 156,0 |
| `b9a562fb` | 25 | 20 | 5 | 80,0 % | 1,6 | 86,0 / 159,0 |
| `276b56c2` | 19 | 19 | 0 | 100,0 % | 1,4 | 67,4 / 125,3 |
| **Total (15 sesiones)** | **1171** | **627** | **544** | **53,5 %** | — | 95,3 / 319,7 |

**Resultado.** En las 15 sesiones faltan 544 de 1171 `seq` esperados: integridad total de **53,5 %**. Solo 2 sesiones (`d221b366` y `276b56c2`) llegan al 100 %; las otras 13 quedan entre 25,7 % y 84,0 %. RNF7 exige ≥ 99 %, así que **no se cumple con la exportación disponible (❌)**. Sin el log Serial no se puede separar un evento perdido por desborde de la cola de uno ausente en el CSV de la consola (F4).

**Muestra de datos almacenados.** La exportación del Proyecto Final no está en el repositorio. La muestra disponible es la de la P4 (PF-03): [`historial-muestra.csv`](evidencias/pruebas/PF-04/historial-muestra.csv) (50 ítems: 8 `sample`, 40 `occupancy_changed` y 2 `barrier_changed`) y [`historial-barrera.csv`](evidencias/pruebas/PF-04/historial-barrera.csv) (38 `barrier_changed`). Esos 84 eventos están dentro de los 1003 del reporte. La página 5 ([`pagina-5.png`](evidencias/proyecto-final/reportes/pagina-5.png)) muestra además las últimas 8 estancias del 9-Dic, con su `bootId`, plaza, entrada y salida.

### 5.4 Indicadores obtenidos en los reportes

Datos de PF-08: 1003 eventos de `smartpark-grupo9-01`, del 19-Nov al 9-Dic-2026. Ocupación, saturación y permanencia usan la configuración de 4 plazas, con ≈ 157,8 min observados. Son datos de pruebas en la maqueta, con carritos movidos a mano, y no de un parqueo en uso. Los valores muestran que cada indicador se calcula y qué decisión permitiría, no el comportamiento real de los conductores.

| Página | Indicador | Valor con los datos del Proyecto Final | Decisión que permite |
|---|---|---|---|
| 1 · Resumen | Eventos por día y totales; % de aperturas por voz o legado; latencia mediana Δ0; auditoría de la exportación | 1003 eventos en 9 días con datos (máximo 311 el 9-Dic); 87 muestras, 678 transiciones, 98 aperturas y 94 cierres; 20,4 % de aperturas de Alexa (legado); Δ0 mediana 41,9 s; 1005 leídos, 0 duplicados, 2 pruebas manuales, 0 inválidos | Saber si el parqueo se usa y si los datos están completos y al día antes de decidir |
| 2 · Ocupación (M1) | % de ocupación por plaza y franja; entradas y minutos ocupados por plaza | Ocupación total 31,0 %: plaza 1 32,4 %, plaza 2 32,3 %, plaza 3 29,8 %, plaza 4 29,5 %. Cobertura 99,9 %. Entradas 105 / 70 / 90 / 82 y minutos ocupados 51,06 / 50,94 / 47,05 / 46,54 de ≈ 157,7 por plaza. Franjas con más ocupación: 12 h (84,9 %) y 16 h (72,3 %) | Horarios de mayor demanda y tarifas por franja; uso parejo de las 4 plazas, sin una plaza ni un sensor anómalos |
| 3 · Barrera por origen (M2) | Aperturas y cierres por origen; ciclos, tiempo abierta y duración de la apertura | Alexa · Voz V1 (legado): 20 aperturas, 24 cierres, 17 ciclos, 14,89 min abierta, máx 378,9 s, mediana 13,6 s. Edge · Local / Automático: 78 aperturas, 70 cierres, 58 ciclos, 5,20 min abierta, máx 78,7 s, mediana 1,5 s. Sin eventos `voz` ni `nube` | Cuánto se usa la voz frente a la operación local. Las aperturas por voz quedan abiertas más tiempo (mediana 13,6 s frente a 1,5 s), lo que sugiere un cierre automático o una alerta tras un tiempo máximo |
| 4 · Saturación (M3) | Tiempo lleno, bloqueo activo, episodios de lleno, vehículos esperando con lleno; telemetría del HC-SR04 | 16,99 de 157,84 min lleno (10,8 %); bloqueo de apertura activo 2,68 min; 87 episodios de lleno; 9 observaciones de vehículo en la entrada con el parqueo lleno. HC-SR04: mín 2,6, máx 366,8 y media 41,2 cm; vehículo en 25,8 % de las muestras | Si la capacidad alcanza: con 10,8 % del tiempo lleno y vehículos esperando, en un uso real indicaría evaluar más plazas o tarifas de horas pico |
| 5 · Permanencia (M4) | Permanencia media, mediana y P95 por plaza; rotación; distribución por tramo | 265 estancias completas, todas < 15 min. Media 13,2 s, mediana 1,1 s y P95 61,2 s (P95 máximo en la plaza 2: 125,2 s). Rotación 8,3 por plaza y día | Tiempo máximo de estadía y tarifas por tramo. Con estancias de segundos, los valores reflejan las pruebas y no sirven todavía para fijar tarifas |
| 6 · Calidad de datos | Integridad M/N por `bootId`; duración de la sesión; Δ0 | 15 sesiones del visual: integridad total 53,5 % (25,7 %–100 % por sesión); Δ0 media 95,3 s, máx 319,7 s, 13,7 % ≤ 15 s (5.3) | No usar los conteos absolutos como totales exactos. Revisar la cola del histórico antes de un uso real (F4, F5) |

<img src="evidencias/proyecto-final/reportes/pagina-1.png" alt="Página 1: resumen diario y auditoría de la exportación" width="640">

*Página 1 · Resumen: 1003 eventos, 98 aperturas, 94 cierres y la auditoría de la exportación (1005 leídos, 0 duplicados, 2 pruebas). Captura de Isabella Montes, commit `1cfeca8`.*

<img src="evidencias/proyecto-final/reportes/pagina-2.png" alt="Página 2: mapa de calor de ocupación por plaza y hora" width="640">

*Página 2 · Ocupación: mapa de calor por plaza y franja, y desempeño por plaza (31,0 % de ocupación total, cobertura 99,9 %). Captura de Isabella Montes, commit `1cfeca8`.*

<img src="evidencias/proyecto-final/reportes/pagina-3.png" alt="Página 3: aperturas y cierres por día y origen" width="640">

*Página 3 · Barrera por origen: legado 20 aperturas y 24 cierres, edge 78 y 70; tiempo abierta y duración de la apertura. Captura de Isabella Montes, commit `1cfeca8`.*

<img src="evidencias/proyecto-final/reportes/pagina-6.png" alt="Página 6: integridad por bootId y latencia" width="640">

*Página 6 · Calidad de datos: integridad M/N y Δ0 por sesión (5.3). Captura de Isabella Montes, commit `861d6a3`.*

### 5.5 Análisis de la decisión Edge / Nube

| Regla | Edge, medido | Camino equivalente en la Nube | ¿Funciona sin red? |
|---|---|---|---|
| E1 IR → LED | Máx 0,167 s (PNF-02) | Shadow → regla → Lambda → `desired` → `delta` | Sí (Edge) / No (Nube) |
| E5 apertura automática | Máx 1,83 s, media 1,43 s (PNF-04, n = 3, cota superior) | ídem | Sí / No |
| E6 cierre automático | Máx 1,17 s, media 0,98 s (PNF-04, n = 3, cota superior) | ídem | Sí / No |
| E2 / E3 bloqueos | E3 observado en PF-07 (sin tiempo); E2 sin prueba en vivo | ídem | Sí / No |

- **Tiempo.** Una decisión en el Edge tardó como máximo 0,167 s (IR → LED), y la apertura y el cierre automáticos, incluida la espera de 3 lecturas y el recorrido del servo, como máximo 1,83 s y 1,17 s. Una orden de voz, que recorre Alexa → Lambda → Shadow → ESP32, tardó en la P4 1,9 s de media y hasta 4 s. Una regla en la Nube recorrería un camino parecido, así que cada decisión pasaría de décimas de segundo a segundos: para E5, un conductor esperando frente a la barrera.
- **Disponibilidad.** En la P4 la reconexión tardó de 1 a 4 min. Con las reglas en la Nube, la barrera quedaría sin control durante cada corte; en el Edge, E1–E6 no dependen de la red (RNF10).
- **Costo de la decisión.** Cambiar una regla del Edge exige reprogramar el ESP32. Por eso el modo y el antirrebote se exponen por el Shadow (RF14), y las reglas que necesitan histórico o varios parqueos se proponen en la Nube (8).

### 5.6 Desviaciones

| # | Diseñado | Implementado o medido | Efecto | Tratamiento |
|---|---|---|---|---|
| D1 | Reapertura del portal con un pulsador (ejemplo de RF16) | Reapertura por Serial (`WIFI_CONFIG`, `WIFI_RESET CONFIRM`) y apertura automática si falla la red | Cambiar de red mientras la anterior funciona exige el cable USB | 1.2; recomendación en 8 |
| D2 | Exportador instalable solo con `requirements.txt` | En Windows falta `tzdata` | La exportación y sus pruebas fallan hasta instalarlo a mano | 3.5; recomendación en 8 |
| D3 | Operación continua con AWS | La conexión se corta a los 60 min conectados (`AWS_DEMO_MAX_CONNECTED_MS`) | Pasados 60 min el control local sigue, pero sin Shadow ni histórico hasta reiniciar | Límite de la demo (1.1); con `0` el límite se desactiva ([`config.example.h`](../include/config.example.h#L103)) |
| D4 | RNF3, RNF4, RNF6, RNF8 medidos en vivo | Sin prueba en vivo en el Proyecto Final | Su cumplimiento se apoya en PA-02 o queda ⬜ (5.1) | Plan simplificado (4.1) |
| D5 | Pruebas nuevas completas: PF-05 a PF-07 con todos sus casos, PNF-03 a PNF-06 con 10 repeticiones o 30 min | PF-05 a PF-07 parciales; PNF-04 con 3 ciclos del video de PF-06; PNF-03, PNF-05 y PNF-06 sin ejecutar | RF16, E2, E3, RNF1, RNF13 y RNF14 quedan ⚠️ o ⬜; RNF7 solo se midió sobre la exportación (❌) | Fichas F1–F3 (4.4); recomendación en 8 |
| D6 | Reportes alimentados por `Query` con el perfil de solo lectura (RF18) | El reporte final usa `results-3.csv`, exportado desde la consola y procesado con `--evidence` | El flujo con el perfil queda 🔬; la escritura denegada, ⬜ | 3.5, PF-08 |
| D7 | Histórico sin pérdidas (RNF7) y Δ0 ≤ 15 s | Con ráfagas de prueba, integridad de 53,5 % (25,7 %–100 % por sesión) y Δ0 mediana de 41,9 s | Los conteos del reporte pueden quedar por debajo de lo ocurrido | Fichas F4 y F5; recomendación en 8 |
| D8 | Servo con fuente propia de 5 V (O3) | El SG90 sigue en el pin 3V3 | El brazo completó los 3 ciclos de PF-06; sin una sesión larga no se puede descartar un *brownout* | Sección 6 (O3); recomendación en 8 |

### 5.7 Costo ampliado

Escenario de la P4 (informe entregado, §5.6): un Thing, 30 días con conexión continua (cota superior), frecuencias del código (2.11) y tarifas de `us-east-1` verificadas el 2026-11-21.

| Componente | Uso mensual | Costo sin capa gratuita (USD) |
|---|---|---|
| IoT Core, Lambda y DynamoDB (cálculo de la P4) | ≈ 77 700 mensajes, ≈ 31 500 operaciones de Shadow, ≈ 18 600 invocaciones, ≈ 17 100 escrituras | ≈ 0,15 (peor caso ≈ 0,23) |
| DynamoDB: `Query` de los reportes | 1 exportación/día de ≈ 570 ítems de ≈ 0,6 KB ≈ 342 KB → ≈ 43 RRU/día (lectura eventual) ≈ 1300 RRU/mes | 0,125 por millón → < 0,001 |
| DynamoDB: `DescribeTable` | 1 por exportación | Sin costo |
| Transferencia de datos de salida | < 15 MB/mes | Dentro de los 100 GB gratuitos → 0 |
| Herramienta de reportes | Power BI Desktop, archivo local sin publicación en Power BI Service | 0 |
| **Total** | | **≈ 0,15 USD/mes** (< 0,30 de RNF11); con la capa gratuita ≈ 0,01 |

Publicar en Power BI Service con actualización programada costaría una licencia Pro por usuario; para un solo administrador no se justifica (8).

## 6. Atención de observaciones de la Práctica 4 (RF19)

O1–O14 son las observaciones de la revisión de la P4 (nota del informe: 14/16). A1–A4 son acciones que el informe de la P4 prometió en sus secciones 5.5 y 7.1 y que ninguna observación cubre; las promesas de su sección 4.4 quedan dentro de O3 y O12. Cada fila se verificó contra el código y el historial de `main` (`a9411`, 10-Dic-2026). Desde `a6c51fe` (7-Dic) no hay cambios en `src/`, `include/` ni `aws/`.

| ID | Observación de la P4 | Acción realizada (o justificación) | Evidencia | Responsable | Estado |
|---|---|---|---|---|---|
| O1 | RF12: la voz se registra como `legado`, porque la skill escribe `desired.barrera` (V1). | [`set_barrier()`](../lambda/services/shadow_service.py#L90-L99) escribe `desired.orden_barrera` (V2) con `id`, `objetivo`, `origen: "voz"`, `solicitada_ms` y `vence_s`, y pone `desired.barrera` en `null`. El firmware ya aceptaba V2 ([`applyDesired()`](../src/AwsIoTManager.cpp#L327-L355)). El cambio llegó al final del periodo exportado, así que el histórico todavía no tiene eventos `voz` (PF-08). | [`1cb9985`](https://github.com/ciriarte-dev/smartpark-iot-final-project/commit/1cb9985); PA-03 ([`lambda-unittest.txt`](evidencias/proyecto-final/pruebas-automaticas/lambda-unittest.txt)) | Henry | ✅ Atendida |
| O2 | El *backoff* duplica la espera hasta 300 s; tras un corte de más de ≈ 20 min se agotan los 10 intentos y no reconecta sin reiniciar. | Con el portal, el WiFi se reintenta cada 30 s sin límite y el contador de intentos de AWS se reinicia al reasociar ([`networkStep()`](../src/AwsIoTManager.cpp#L201-L207)): un corte de WiFi ya no agota los intentos. Un corte solo de AWS, con el WiFi activo, sigue deteniéndose tras 10 intentos (`AWS_MAX_CONNECTION_ATTEMPTS`). | [`fc0aa`](https://github.com/ciriarte-dev/smartpark-iot-final-project/commit/fc0aa); suite RF16 de PA-02 | Henry | ⚠️ Atendida parcialmente |
| O3 | Servo SG90 alimentado desde 3V3: *brownout* probable (F1). | No atendida. El SG90 sigue en el pin 3V3 ([`firmware-v2.md`](firmware-v2.md#cableado-del-montaje)) y no hay foto de una fuente de 5 V. En PF-06 el brazo completa los 3 ciclos, con un recorrido de ≈ 0,2 s, así que los resultados medidos no muestran falta de torque. Un *brownout* solo se descartaría con la sesión larga de PNF-05, que no se hizo. | [Circuito en 2.3](#23-diagrama-de-circuito), [`maqueta-final-pf06.jpg`](evidencias/montaje/maqueta-final-pf06.jpg) | — | No atendida |
| O4 | Permisos amplios en la consola: `iot:*` sobre `*`, `AWSIoTFullAccess`, `AmazonDynamoDBFullAccess`. | No atendida. Las capturas de la consola de la P4 siguen mostrando `iot:*` sobre `*` en `SmartParkPolicy` y `AWSIoTFullAccess` / `AmazonDynamoDBFullAccess` en el rol de la skill. Las plantillas versionadas son de mínimo privilegio ([`aws-iot-policy.example.json`](aws-iot-policy.example.json), [`processor-execution-policy.example.json`](../aws/history/processor-execution-policy.example.json), [`alexa-execution-policy.example.json`](../lambda/iam/alexa-execution-policy.example.json)), pero no hay evidencia de que se hayan aplicado. Se mantuvieron porque el sistema y las pruebas finales corrieron con esa configuración; el alcance es una cuenta académica con un solo *Thing*. | [`politica.png`](evidencias/aws-iot/politica.png), [`iam-rol.png`](evidencias/aws-iot/iam-rol.png), 3.3 | — | No atendida |
| O5 | El firmware no imprime `esp_reset_reason()` ni el heap. | No atendida: `setup()` y `STATUS` no imprimen la causa de reinicio ni el heap. Solo hacen falta para diagnosticar reinicios, y no hubo una sesión larga en la que analizarlos (PNF-05). | [`main.cpp`](../src/main.cpp#L128-L141) | — | No atendida |
| O6 | Las aperturas rechazadas por E2 no llegan al histórico. | No atendida: el firmware no publica `order_rejected` y la Lambda del histórico no tiene ese tipo. El resultado de cada orden sigue disponible en `reported.ultima_orden` (2.8), pero el reporte no puede contar órdenes rechazadas. | [`validate_event()`](../lambda/history_lambda_function.py#L87-L108) | — | No atendida |
| O7 | Una sola sesión de pruebas, sin log serie ni exportación de CloudWatch. | Las pruebas nuevas tienen evidencia propia en `docs/evidencias/proyecto-final/<ID>/` (capturas, 2 videos y las 6 páginas del reporte), y el reporte usa la exportación del periodo (1003 eventos). No se archivó ningún log Serial ni el CSV exportado. | [4.2](#42-pruebas-funcionales), [PF-08](evidencias/proyecto-final/PF-08/) | Henry, Isabella | ⚠️ Atendida parcialmente |
| O8 | Estabilidad medida 10 min (no 15). | No atendida: no se registró la sesión de 30 min de PNF-05. RNF1 queda ⬜. | [4.3](#43-pruebas-no-funcionales) | — | No atendida |
| O9 | Respuesta por voz cronometrada en segundos enteros; cortes de red en minutos. | Los tiempos de E5 y E6 se midieron cuadro a cuadro por `pts_time`, con ±0,033 s, media y máximo, pero con 3 repeticiones en lugar de 10. RNF4, RNF6 y RNF13 no se midieron. | [PNF-04](evidencias/proyecto-final/PNF-04/) | Carlos (medición), Henry (video) | ⚠️ Atendida parcialmente |
| O10 | 7 de 40 transiciones IR; latencia de almacenamiento (Δ1) sin medir. | La integridad por identificador (`bootId` / `seq`) y Δ0 se calculan en la página 6 del reporte: 53,5 % en 15 sesiones (5.3), sin el cruce con el log Serial. RNF3 queda 🔬 y Δ1 (RNF8), ⬜. | [5.3](#53-datos-almacenados-e-integridad-por-identificador) | Isabella | ⚠️ Atendida parcialmente |
| O11 | RNF10, E2, E3, E4 y la vinculación solo con pruebas automáticas. | E5 y E6 se probaron en vivo (PF-06) y E3 en parte (PF-07, solo con presencia). E2 no tuvo prueba en vivo. E4, RNF10 y la vinculación siguen 🔬. | [PF-06, PF-07](#42-pruebas-funcionales) | Henry | ⚠️ Atendida parcialmente |
| O12 | Ninguna falla se volvió a medir tras identificar su causa. | No atendida: las fichas F1–F5 registran síntoma, causa probable y lo que faltó, pero ninguna tuvo corrección ni nueva medición antes de la entrega. | [4.4](#44-análisis-de-fallas-correcciones-y-nueva-medición) | — | No atendida |
| O13 | Endpoint real de AWS IoT en la plantilla de configuración. | No atendida: [`config.example.h`](../include/config.example.h#L16) contiene el endpoint real, reintroducido en `e76d5`. No es una credencial, porque la conexión exige el certificado X.509 y la clave privada, que no están en el repositorio. | 3.3 | — | No atendida |
| O14 | Trabajo desigual y commits en ráfaga. | Cada integrante trabajó con su cuenta, en ramas integradas por *pull request*, con un reparto por roles: Henry, firmware, AWS, skill y pruebas PF-05 a PF-07; Isabella, reportes; Carlos, informe, diagramas y documentación. En `main` (`a9411`, 10-Dic-2026), `git shortlog -sne main` uniendo las cuentas y correos de cada integrante da: Carlos 120 commits (113 + 7 *merges*), Isabella 20 (15 + 5) y Henry 18 (11 + 7). La cantidad sigue desigual: 109 de los 113 commits sin *merge* de Carlos son de documentación (`docs`). | Historial de commits | Equipo | ⚠️ Atendida parcialmente |
| A1 | El firmware no registra la hora ni el `eventId` de cada publicación del histórico. | No atendida: [`HistoryPublisher::publish()`](../src/HistoryPublisher.cpp#L135-L158) no imprime `epoch_ms` ni `eventId`. Sin esa traza, la integridad se calcula solo con los `seq` de la exportación (5.3). | — | — | No atendida |
| A2 | TTL (`expiresAt`, 13 meses) en `SmartParkHistory`. | No se aplicó. Con un Thing y unos pocos miles de ítems dentro de la capa gratuita (25 GB), la retención no influye en ningún RF ni en el costo (RNF11). Queda como recomendación (8). | [`table.example.json`](../aws/history/table.example.json) | — | No atendida — justificada |
| A3 | GSI `eventType` + `eventKey` para paneles de varios Things. | No se aplicó. El exportador consulta un Thing con `Query` sobre la clave primaria (RF18); el índice solo sirve para varios parqueos, que este caso no tiene (1.2). | [`table.example.json`](../aws/history/table.example.json), [`export_history.py`](../reports/powerbi/export_history.py#L74-L90) | — | No atendida — justificada |
| A4 | La respuesta de voz no explica un bloqueo (`reported.ultima_orden`). | Tras un cierre por voz, la skill lee `reported.ultima_orden` con un solo GET y explica si quedó `bloqueada` (con o sin vehículo correlacionado), `vencida` o `no_disponible` (2.12). Una apertura bloqueada por E2 todavía no se explica. El video de PF-07 es anterior al cambio. | [`1cb9985`](https://github.com/ciriarte-dev/smartpark-iot-final-project/commit/1cb9985); PA-03 | Henry | ⚠️ Atendida parcialmente |

**Resumen:** 18 observaciones: 1 atendida (O1) · 7 atendidas parcialmente (O2, O7, O9, O10, O11, O14, A4) · 8 no atendidas (O3, O4, O5, O6, O8, O12, O13, A1) · 2 no atendidas y justificadas (A2, A3). Las acciones que faltan están en 8.

## 7. Conclusiones

| # | Conclusión | Evidencia |
|---|---|---|
| C1 | Las seis reglas de control corren en el Edge y no dependen de la red. Una decisión local tarda décimas de segundo (IR → LED, máx 0,167 s) y la apertura y el cierre automáticos completos, menos de 2 s (máx 1,83 y 1,17 s con n = 3); un viaje por AWS tarda segundos (5.5). | PNF-02, PNF-04; diseño en 2.6; PA-02 9/9 suites 🔬 |
| C2 | El portal cambia la red sin recompilar y nunca guarda una red que no se conectó, así que un error de tipeo no deja al objeto sin red. | [`saveConnectedProfile()`](../src/WifiProvisioning.cpp#L99-L113); suite RF16 de PA-02 🔬 |
| C3 | Los reportes no pueden modificar el sistema: el exportador lee con un único patrón (P2) y un perfil de solo lectura, o procesa un CSV de la consola, y Power BI no guarda credenciales. Si el acceso falla a mitad de la lectura, se conservan los CSV anteriores. | 3.5; PA-03 del exportador 9/9, incluidas `test_scan_requires_opt_in_and_keeps_filters` y `test_access_denied_mid_query_keeps_previous_exports` 🔬 |
| C4 | Agregar los reportes no cambia el costo: leer el histórico una vez al día cuesta menos de 0,001 USD al mes y el total sigue en ≈ 0,15 USD/mes. | 5.7 |
| C5 | Reutilizar las pruebas de la P4 sobre componentes sin cambios permitió concentrar el plan en lo nuevo. La ejecución quedó corta: PF-05 a PF-07 son parciales, PNF-04 tiene 3 repeticiones y PNF-03, PNF-05 y PNF-06 no se hicieron, así que RNF1, RNF13 y RNF14 quedan como no verificados. RNF7 se midió sobre la exportación y no se cumple (53,5 %). | 4.1, 4.3, sección 6 (O7–O12) |
| C6 | Las mediciones de la P4 sobre componentes que no cambiaron siguen valiendo para el sistema final: error del HC-SR04 de 1,0 cm como máximo, presencia correcta en 46 de 48 lecturas (las 2 restantes dentro de la histéresis) y 86 ítems del histórico con los 9 atributos. | PF-01 a PF-03, PNF-01; comparación de código en 4.1 |
| C7 | El flujo de reportes funciona de punta a punta con datos reales del prototipo: 1003 eventos de tres semanas llegan a las 6 páginas de Power BI con filtros por *Thing* y por fecha. Como son pruebas en la maqueta (estancias con mediana de 1,1 s), los indicadores muestran qué decisión permitirían, no el uso real de un parqueo. | PF-08, 5.4 |
| C8 | La página de calidad de datos cumplió su función: mostró que, con ráfagas de transiciones, faltan 544 de 1171 `seq` en las 15 sesiones (integridad de 53,5 %, por debajo del 99 % de RNF7) y los eventos llegan atrasados (Δ0 mediana 41,9 s). La cola de 16 eventos y una publicación cada 10 s alcanzan para el uso previsto (≈ 570 eventos/día), pero probablemente no para esas ráfagas; separar esa causa de una exportación incompleta exige PNF-05. | 5.3, F4, F5 |

## 8. Recomendaciones

**Pruebas por completar.**
- Completar PF-05 con el log Serial (`pio device monitor -f time`): IP con `WIFI_STATUS`, clave incorrecta con el perfil anterior conservado, reinicio y reapertura con `WIFI_CONFIG`. Medir PNF-03 con 10 configuraciones (F1).
- Grabar el caso lleno de PF-06 (E2) y los 3 cierres con la entrada libre de PF-07, con la captura de `ultima_orden` y la respuesta nueva de Alexa (F2, F3).
- Repetir PNF-04 con 10 aperturas y 10 cierres, la cámara fija y las trazas `SERVO`.
- Hacer la sesión de 30 min de PNF-05 y guardar en el repositorio el log Serial y la exportación del periodo; medir PNF-06 con 10 exportaciones (O7, O8, O10).
- Medir en vivo RNF4 (voz), RNF6 (reconexión) y RNF8 (latencia con CloudWatch), que quedaron ⬜ (D4).

**Observaciones de la P4 sin atender (sección 6).**
- Reemplazar el endpoint de [`config.example.h`](../include/config.example.h#L16) por un marcador (O13).
- Alimentar el SG90 con una fuente de 5 V propia, con masa común y un capacitor junto al servo, y guardar la foto del montaje (O3).
- Reemplazar en la consola `iot:*` y las políticas `FullAccess` por las plantillas de mínimo privilegio del repositorio, volver a probar, exportar las políticas aplicadas y versionar la plantilla IAM de solo lectura de los reportes (`dynamodb:DescribeTable` y `dynamodb:Query` sobre `SmartParkHistory`); probar con ella el rechazo de un `PutItem` (O4, PF-08).
- Imprimir `esp_reset_reason()` al arrancar y `ESP.getFreeHeap()` / `ESP.getMinFreeHeap()` en `STATUS` (O5).
- Publicar `order_rejected` para las órdenes `bloqueada` o `vencida`, aceptarlo en `validate_event()` y contar las órdenes rechazadas en la página 4 (O6).
- Imprimir `epoch_ms` y `eventId` de cada publicación del histórico, para cruzar el log con DynamoDB (A1).
- Reintentar AWS de forma indefinida con el *backoff* de 300 s, también con el WiFi activo (O2).
- Explicar también la apertura bloqueada por E2 en la respuesta de voz (A4).
- Corregir cada falla de 4.4 y repetir su medición (O12).

**Montaje.**
- Agregar un divisor de voltaje en el ECHO del HC-SR04 y un traductor de nivel en la I²C de la LCD (informe de la P4, §7.5).
- Agregar un pulsador de reapertura del portal accesible en la carcasa, para cambiar de red sin USB (D1).
- Usar una barrera con final de carrera: hoy la posición es una estimación por tiempo. Agregar un sensor de seguridad bajo el brazo, porque el HC-SR04 solo ve la zona de entrada.

**Firmware.**
- Ampliar la cola de plazas del histórico o publicar en lotes, para que una ráfaga de transiciones no consuma `seq` sin publicarlos ni atrase Δ0 (F4, F5).
- Guardar la cola del histórico en flash y publicar con QoS 1, para no perder eventos en un reinicio.
- Mostrar en la LCD que el portal está activo, para que el encargado sepa a qué red conectarse sin abrir el monitor serie.

**Nube.**
- Agregar reglas que el Edge no puede cumplir: avisar si el Thing deja de reportar (Lambda programada cada 5 min con `Query` P3 y SNS) y alertar si la ocupación supera el 90 % durante una hora.
- Con varios parqueos, agregar el GSI `eventType` + `eventKey` y el TTL de 13 meses (A2 y A3).
- Para un uso continuo, compilar con `AWS_DEMO_MAX_CONNECTED_MS = 0` (D3) y controlar el gasto con una alerta de AWS Budgets de 1 USD/mes.

**Seguridad.**
- Activar el cifrado de flash y de NVS del ESP32: hoy el perfil WiFi y los certificados quedan en la flash sin cifrar.
- Con varios parqueos, registrar cada objeto con *fleet provisioning* de AWS IoT y revocar el certificado de un objeto perdido.

**Monitoreo.**
- Crear alarmas de CloudWatch sobre `Errors` de `SmartParkHistoryProcessor` y un filtro de métricas sobre `history_invalid`: hoy un evento descartado solo se ve leyendo los logs.

**Proceso.**
- Repartir la documentación y las pruebas entre los integrantes y hacer commits por tarea lógica, para que el historial refleje el trabajo de cada uno (O14).

**Reportes.**
- Alimentar el reporte con `export_history.py --profile` y `Query` en lugar del CSV de la consola, y versionar el `resumen.json` de cada exportación (D6).
- Agregar una alerta de tiempo máximo con la barrera abierta: las aperturas por voz quedan abiertas más tiempo (mediana 13,6 s frente a 1,5 s en el Edge; máximo 378,9 s).
- Agregar `tzdata` a `reports/powerbi/requirements.txt` (D2).
- Programar la exportación diaria (Programador de tareas de Windows o una Lambda programada).
- Para varios usuarios: exportar el histórico a S3 con una Lambda programada y publicar el reporte en Power BI Service con actualización automática; la credencial de lectura quedaría en el *gateway* y no en cada equipo.

## 9. Anexos

### 9.1 Glosario

| Término | Significado |
|---|---|
| Thing | Registro del objeto en AWS IoT Core (`smartpark-grupo9-01`) |
| Device Shadow | Documento JSON con el estado `desired` (pedido) y `reported` (real) del Thing |
| `delta` | Diferencia entre `desired` y `reported` que AWS envía al objeto |
| Edge | Lógica que corre en el ESP32 |
| Portal cautivo | Página web que abre el ESP32 en su propio punto de acceso para configurar la red |
| NVS | Memoria no volátil del ESP32 donde persisten el perfil de red, el modo y la cuota |
| Antirrebote | Tiempo que una lectura del IR debe mantenerse antes de aceptarse |
| `eventId` | Identificador de evento: `bootId` (128 bits aleatorios por arranque) + `seq` (contador) |
| Backoff | Espera creciente entre reintentos de conexión |
| RRU / WRU | Unidades de lectura y escritura bajo demanda de DynamoDB |
| Power Query / DAX | Lenguajes de transformación de datos y de cálculo de Power BI |

### 9.2 Referencias

- Enunciado del Proyecto Final: [`Proyecto_final.md`](../Proyecto_final.md).
- Informe entregado de la Práctica 4: enlace en 4.1. La copia local [`informe-practica-4.md`](informe-practica-4.md) es anterior a su sesión de pruebas del 22-Nov y no se modifica; los resultados de la P4 se citan del informe entregado.
- AWS IoT Device Shadow: <https://docs.aws.amazon.com/iot/latest/developerguide/iot-device-shadows.html>
- Reglas de AWS IoT: <https://docs.aws.amazon.com/iot/latest/developerguide/iot-rules.html>
- DynamoDB, consultas con condición de clave: <https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Query.KeyConditionExpressions.html>
- AWS Lambda con Python: <https://docs.aws.amazon.com/lambda/latest/dg/lambda-python.html>
- Alexa Skills Kit, modelo de interacción: <https://developer.amazon.com/en-US/docs/alexa/custom-skills/create-the-interaction-model-for-your-skill.html>
- WiFiManager: <https://github.com/tzapu/WiFiManager>
- Power BI Desktop, conector Texto/CSV: <https://learn.microsoft.com/power-query/connectors/text-csv>

### 9.3 Evidencias de las pruebas

| Evidencia | Ubicación |
|---|---|
| Pruebas heredadas de la P4 | [`evidencias/pruebas/`](evidencias/pruebas/) (enlaces por prueba en 4.2 y 4.3) |
| Pruebas nuevas: capturas, videos, cuadros y mediciones | [`PF-05`](evidencias/proyecto-final/PF-05/) · [`PF-06`](evidencias/proyecto-final/PF-06/) · [`PF-07`](evidencias/proyecto-final/PF-07/) · [`PF-08`](evidencias/proyecto-final/PF-08/) · [`PNF-03`](evidencias/proyecto-final/PNF-03/) · [`PNF-04`](evidencias/proyecto-final/PNF-04/) · [`PNF-05`](evidencias/proyecto-final/PNF-05/) · [`PNF-06`](evidencias/proyecto-final/PNF-06/); cada `README.md` describe el resultado y lo que falta |
| Salidas de las pruebas automáticas | [`evidencias/proyecto-final/pruebas-automaticas/`](evidencias/proyecto-final/pruebas-automaticas/) |
| Muestra de datos de DynamoDB | [`historial-muestra.csv`](evidencias/pruebas/PF-04/historial-muestra.csv), [`historial-barrera.csv`](evidencias/pruebas/PF-04/historial-barrera.csv) (5.3) |
| Capturas del reporte | [`evidencias/proyecto-final/reportes/`](evidencias/proyecto-final/reportes/) (9.6) |
| Fotos del prototipo | [`maqueta-final-pf06.jpg`](evidencias/montaje/maqueta-final-pf06.jpg) (cuadro del video de PF-06), [`foto-circuito-protoboard.jpeg`](evidencias/montaje/foto-circuito-protoboard.jpeg) (P4) |

### 9.4 Configuraciones exportadas

| Configuración | Archivo |
|---|---|
| Plantilla del objeto (sin certificados ni claves; incluye el endpoint, O13) | [`config.example.h`](../include/config.example.h), [`secrets.example.h`](../include/secrets.example.h) |
| Política de AWS IoT | [`aws-iot-policy.example.json`](aws-iot-policy.example.json), [`device-publish-policy.example.json`](../aws/history/device-publish-policy.example.json) |
| Regla de AWS IoT | [`iot-rule.example.json`](../aws/history/iot-rule.example.json), [`iot-invoke-permission.example.json`](../aws/history/iot-invoke-permission.example.json) |
| Roles IAM | [`lambda/iam/`](../lambda/iam/), [`processor-execution-policy.example.json`](../aws/history/processor-execution-policy.example.json) |
| Tabla de DynamoDB | [`table.example.json`](../aws/history/table.example.json) |
| Modelo de la skill | [`es-US.smartpark-v2.final.json`](../alexa/es-US.smartpark-v2.final.json) |
| Acceso a datos de los reportes | [`export_history.py`](../reports/powerbi/export_history.py) y [README de Power BI](../reports/powerbi/README.md), con los permisos de solo lectura descritos; sin plantilla IAM versionada (O4) |

### 9.5 Diagramas

| # | Diagrama | Imagen | Fuente |
|---|---|---|---|
| 01 | Bloques | [PNG](diagrams/proyecto-final/01-bloques.png) | [`.mmd`](diagrams/proyecto-final/01-bloques.mmd) |
| 02 | Arquitectura | [PNG](diagrams/proyecto-final/02-arquitectura.png) | [`.html`](diagrams/proyecto-final/02-arquitectura.html) |
| 03 | Circuito | [PNG](diagrams/proyecto-final/03-circuito.png) | [`.excalidraw`](diagrams/proyecto-final/03-circuito.excalidraw) |
| 04 | Clases del firmware | [PNG](diagrams/proyecto-final/04-clases-firmware.png) | [`.mmd`](diagrams/proyecto-final/04-clases-firmware.mmd) |
| 05 | Clases de las Lambdas | [PNG](diagrams/proyecto-final/05-clases-lambdas.png) | [`.mmd`](diagrams/proyecto-final/05-clases-lambdas.mmd) |
| 06 | Consulta de un sensor por voz (P4) | [PNG](diagrams/06-secuencia-consulta.png) | [`.mmd`](diagrams/06-secuencia-consulta.mmd) |
| 07 | Orden de barrera por voz | [PNG](diagrams/proyecto-final/07-secuencia-comando.png) | [`.mmd`](diagrams/proyecto-final/07-secuencia-comando.mmd) |
| 07b, 08, 09 | Secuencias sin cambios (P4) | [07b](diagrams/07b-secuencia-modo.png) · [08](diagrams/08-secuencia-almacenamiento.png) · [09](diagrams/09-secuencia-edge-plaza.png) | `.mmd` junto a cada imagen |
| 10 | Bloqueo de apertura (E2) | [PNG](diagrams/proyecto-final/10-secuencia-edge-bloqueo.png) | [`.mmd`](diagrams/proyecto-final/10-secuencia-edge-bloqueo.mmd) |
| 11, 11b | Modo de control y barrera automática | [11](diagrams/proyecto-final/11-estados-control.png) · [11b](diagrams/proyecto-final/11b-estados-barrera.png) | [`11.mmd`](diagrams/proyecto-final/11-estados-control.mmd) · [`11b.mmd`](diagrams/proyecto-final/11b-estados-barrera.mmd) |
| 12, 13 | Plaza y modelo de datos (P4) | [12](diagrams/12-estados-plaza.png) · [13](diagrams/13-modelo-datos.png) | `.mmd` junto a cada imagen |
| 14a, 14b | Red WiFi y sesión AWS | [14a](diagrams/proyecto-final/14a-arranque-wifi.png) · [14b](diagrams/proyecto-final/14b-sesion-aws.png) | [`14a.mmd`](diagrams/proyecto-final/14a-arranque-wifi.mmd) · [`14b.mmd`](diagrams/proyecto-final/14b-sesion-aws.mmd) |
| 15 | Apertura y cierre automáticos | [PNG](diagrams/proyecto-final/15-secuencia-edge-automatica.png) | [`.mmd`](diagrams/proyecto-final/15-secuencia-edge-automatica.mmd) |
| 16 | Flujo de datos hacia los reportes | [PNG](diagrams/proyecto-final/16-flujo-reportes.png) | [`.mmd`](diagrams/proyecto-final/16-flujo-reportes.mmd) |
| 17 | Configuración de red por portal cautivo | [PNG](diagrams/proyecto-final/17-secuencia-portal.png) | [`.mmd`](diagrams/proyecto-final/17-secuencia-portal.mmd) |
| 18 | Vinculación con PIN | [PNG](diagrams/proyecto-final/18-secuencia-vinculacion.png) | [`.mmd`](diagrams/proyecto-final/18-secuencia-vinculacion.mmd) |

### 9.6 Reportes

Reporte [`SmartPark_Reportes.pbix`](../reports/powerbi/SmartPark_Reportes.pbix) (`80dd238`) y su [PDF](../reports/powerbi/SmartPark_Reportes.pdf) (`43d1933`), de Isabella Montes (PR #18, 10-Dic-2026); modelo y páginas en [`modelo-y-tablas-powerbi.md`](../reports/powerbi/modelo-y-tablas-powerbi.md). Las capturas muestran los datos del Proyecto Final: 1003 eventos del 19-Nov al 9-Dic-2026 (primer evento 19-Nov 20:32 UTC, último 10-Dic 00:52 UTC), procesados el 10-Dic a las 10:52 UTC desde `results-3.csv` (`evidence_csv`). Valores en 5.4.

| Página | Captura |
|---|---|
| 1 · Resumen ejecutivo | [pagina-1.png](evidencias/proyecto-final/reportes/pagina-1.png) (`1cfeca8`) |
| 2 · Ocupación por plaza y hora | [pagina-2.png](evidencias/proyecto-final/reportes/pagina-2.png) (`1cfeca8`) |
| 3 · Barrera por origen | [pagina-3.png](evidencias/proyecto-final/reportes/pagina-3.png) (`1cfeca8`) |
| 4 · Saturación | [pagina-4.png](evidencias/proyecto-final/reportes/pagina-4.png) (`861d6a3`) |
| 5 · Permanencia | [pagina-5.png](evidencias/proyecto-final/reportes/pagina-5.png) (`861d6a3`) |
| 6 · Calidad de datos | [pagina-6.png](evidencias/proyecto-final/reportes/pagina-6.png) (`861d6a3`) |
