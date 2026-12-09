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

**Commit evaluado:** <!-- PENDIENTE (Carlos, en la entrega): hash del último commit de main antes de la entrega. -->

**Convención de estados:** ✅ Cumple · ⚠️ Cumple parcialmente · ❌ No cumple · 🔬 Verificado solo con prueba automática · ⬜ No verificado · — No aplica.

**Informe anterior:** [Práctica 4, informe entregado (`49b544f`)](https://github.com/ciriarte-dev/smartpark-iot-practice-4-aws-alexa/blob/49b544f/docs/informe-practica-4.md). La copia local [`informe-practica-4.md`](informe-practica-4.md) es anterior a su sesión de pruebas y no se modifica (9.2).

**Verificación contra el enunciado:** [9.7](#97-verificación-contra-el-enunciado).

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
| Barrera en `automatico` | Solo bloqueo de la apertura sin plazas libres; el cierre explícito siempre se aceptaba | **Apertura y cierre automáticos** según la presencia que mide el HC-SR04 ([`AutomaticBarrier::update()`](../include/AutomaticBarrier.h#L48)). Un cierre explícito (voz o Serial) solo se ejecuta con la entrada confirmada libre ([`applyPending()`](../src/AwsIoTManager.cpp#L44), [`main.cpp`](../src/main.cpp#L96)) |
| Uso del HC-SR04 | Consulta por voz; no intervenía en el control | Consulta por voz y **entrada de la lógica de la barrera** |
| Reportes | 4 mockups (RF15) | **Reporte implementado en Power BI** ([`SmartPark_Reportes.pbix`](../reports/powerbi/SmartPark_Reportes.pbix), [PDF](../reports/powerbi/SmartPark_Reportes.pdf)) con filtros por *Thing* y por fecha (RF17) |
| Flujo de datos | Consulta manual en la consola de DynamoDB | [`export_history.py`](../reports/powerbi/export_history.py) → CSV → Power BI (RF18) |
| Skill de Alexa | 16 intents propios | Los mismos 16 intents (2.12) <!-- PENDIENTE (Carlos, en la entrega): actualizar si Henry implementa el formato V2 (orden_barrera, origen "voz"); ver O1 en la sección 6. --> |

**Actores.**

| Actor | Rol |
|---|---|
| Conductor | Llega a la barrera y ocupa o libera plazas. Lo detectan el HC-SR04 (entrada) y los IR (plazas). |
| Encargado (usuario de Alexa) | Consulta la disponibilidad, abre o cierra la barrera y cambia el modo y el antirrebote por voz. Configura la red del objeto desde el portal cautivo. |
| Administrador | Genera el PIN de vinculación con `SmartParkPairingAdmin` y usa los reportes de Power BI para decidir. |
| Objeto inteligente | Thing `smartpark-grupo9-01`: mide, decide en el Edge, actúa y publica el estado y el histórico. |

**Escenario.** El encargado enciende el objeto en un parqueo nuevo. Como no hay una red guardada, el ESP32 abre el portal `SmartPark-Config` y el encargado elige la red desde el celular. Con el parqueo en `automatico`, llega un vehículo: el HC-SR04 confirma la presencia en 3 lecturas seguidas (≈ 1,5 s con muestreo de 500 ms) y, si hay al menos una plaza confirmada libre, la barrera se abre. Cuando la entrada queda despejada, se cierra sola. Si las cuatro plazas están ocupadas, la barrera no se abre y la LCD muestra `APERTURA BLOQ.`. Cada movimiento y cada cambio de plaza quedan en `SmartParkHistory`. El administrador revisa en Power BI la ocupación, la saturación y las aperturas por origen para decidir horarios y tarifas.

**Límites.**
- El SG90 no tiene realimentación: la posición de la barrera es una estimación por tiempo (`SERVO_TRAVEL_MS = 700` ms, [`config.example.h`](../include/config.example.h#L62)).
- La barrera no es un dispositivo de seguridad. Si el HC-SR04 detecta un vehículo durante un cierre automático, la barrera se vuelve a abrir ([`AutomaticBarrier.h`](../include/AutomaticBarrier.h#L58)). Aun así, el sensor solo ve la zona de entrada, no el espacio bajo el brazo.
- Para limitar el consumo de AWS en la demo, la conexión se corta tras 60 min conectados acumulados (`AWS_DEMO_MAX_CONNECTED_MS`, [`config.example.h`](../include/config.example.h#L103)). El control local sigue activo.

**Restricciones del enunciado (§2).**

| Restricción | Cumplimiento |
|---|---|
| LEDs no como únicos actuadores | Servo SG90 (barrera) y LCD 16×2, además de los 8 LEDs (1.2) |
| Uso justificado del ultrasónico | El HC-SR04 detecta el vehículo en la barrera y decide E3, E5 y E6; los IR no ven la entrada (1.2) |
| Actuadores a ≤ 12 V DC | Única alimentación: USB de 5 V. El pin 5V/VIN alimenta la LCD y el HC-SR04; el pin 3V3, los IR y el servo; los LEDs, los GPIO a 3,3 V (2.3) |
| Vinculación usuario ↔ *Thing* | PIN temporal de 300 s y 3 intentos (RF7–RF9, diagrama 18 en 2.5) |
| Seguridad de la P4 | TLS mutuo X.509, sin secretos en el repositorio, mínimo privilegio en las plantillas (3.3) |

<!-- PENDIENTE (Henry, antes de las pruebas): confirmar si el servo pasa a una fuente de 5 V propia con masa común y capacitor (O3) y actualizar la fila de ≤ 12 V DC. -->

### 1.2 Justificación de los objetos, sensores y actuadores

**Cantidad de objetos: uno.** El caso de uso es un parqueo con una sola entrada. Un ESP32 alcanza para todo el hardware: 4 IR, 8 LEDs, el servo, el HC-SR04 (TRIG y ECHO) y la LCD por I²C usan 17 GPIO ([`config.example.h`](../include/config.example.h#L42-L75)). La regla del Edge necesita en el mismo controlador las plazas (IR) y la entrada (HC-SR04): la barrera decide sin pasar por la red y sigue operando sin conexión. Un segundo objeto (por ejemplo, una barrera de salida) no agrega información para los reportes de este caso y duplicaría el costo de hardware y de AWS. El sistema ya admite más parqueos: la tabla usa `thingName` como clave de partición (2.9) y el reporte filtra por *Thing* (2.13).

| Componente | Cantidad | Variable / acción | Por qué esa cantidad y tipo | Alternativas descartadas |
|---|---|---|---|---|
| Sensor IR de reflexión (digital) | 4 (uno por plaza) | Plaza ocupada / libre | La disponibilidad se decide **por plaza**: un sensor por plaza permite contar y saber cuál está libre. Es digital y sin contacto. El antirrebote por software (50–1000 ms) filtra el ruido. | Contador único en la entrada (pierde la plaza concreta y acumula error); ultrasónico por plaza (más caro, 2 GPIO por plaza). |
| HC-SR04 (ultrasónico) | 1 (frente a la barrera) | Distancia y presencia en la entrada (umbral de 15 cm con histéresis de 3 cm) | Responde algo que los IR no ven: **si hay un vehículo esperando en la barrera**. En el Proyecto Final decide la apertura automática y confirma la entrada libre antes de cerrar. | Un quinto IR en la entrada (da sí/no, sin distancia ni umbral configurable). |
| Servo SG90 | 1 | Barrera 0° (cerrada) ↔ 90° (abierta) | Dos posiciones con una sola señal PWM. Es el actuador que no es LED que exige el enunciado. | Motor DC con puente H (necesita finales de carrera); solenoide (carrera corta, consumo sostenido). |
| LED rojo + LED verde | 8 (2 por plaza) | Indicación local de ocupación | El conductor ve desde la entrada qué plaza está libre. Ambos apagados indica `desconocido`. | LED RGB (más pines o un driver). |
| LCD 16×2 con PCF8574 | 1 | Plazas libres y ocupadas; `APERTURA BLOQ.` o `PARQUEO LLENO` | Explica en el sitio el motivo de un bloqueo, también sin conexión. El módulo I²C usa 2 GPIO. | Solo LEDs (no explican el bloqueo). |

**Reapertura del portal.** Hoy el portal se vuelve a abrir por Serial (USB) con `WIFI_CONFIG` o `WIFI_RESET CONFIRM` ([`main.cpp`](../src/main.cpp#L117-L119)), o se abre solo cuando falla la red guardada ([`WifiProvisioning::step()`](../src/WifiProvisioning.cpp#L133-L137)). El firmware no tiene un pulsador: RF16 lo da como ejemplo, no como obligación, y el mecanismo documentado no exige reprogramar. <!-- PENDIENTE (Henry, antes de las pruebas): si se agrega el pulsador de reapertura, sumar su fila a esta tabla, el GPIO en 2.3 y el código en 3.2; si no, esta justificación queda como definitiva. -->

### 1.3 Requerimientos funcionales

RF1–RF9 vienen de la P3 y RF10–RF14 de la P4, aplicados al sistema final. RF15 (mockups) queda reemplazado por RF17. El estado de cada RF está en 5.1; las pruebas `PF-xx`, `PNF-xx` y `PA-xx` se definen en 4.1 (numeración nueva: no coincide con la de la P4).

| ID | Requerimiento (verificable) | Implementación |
|---|---|---|
| RF1 | Capturar la distancia cada 500 ms (`SENSOR_INTERVAL_MS`) y el estado de cada plaza muestreando los IR cada 10 ms (`IR_SAMPLE_MS`), con antirrebote configurable de 50 a 1000 ms. | [`UltrasonicSensor::measure()`](../src/UltrasonicSensor.cpp#L11), [`Parking::update()`](../src/Parking.cpp#L35) |
| RF2 | Reportar en `state.reported` la distancia y la presencia de la misma muestra, la barrera, las plazas, los conteos, el modo y los parámetros, por evento y con respaldo cada 30 s (`AWS_REPORT_INTERVAL_MS`). Sin lectura válida, enviar `null` en distancia y presencia. | [`AwsIoTManager::report()`](../src/AwsIoTManager.cpp#L476), [`step()`](../src/AwsIoTManager.cpp#L543) |
| RF3 | Recibir el `delta`, aplicarlo (barrera, modo, antirrebote) y confirmarlo en `reported`. | [`receive()`](../src/AwsIoTManager.cpp#L384), [`applyDesired()`](../src/AwsIoTManager.cpp#L296), [`applyPending()`](../src/AwsIoTManager.cpp#L29) |
| RF4 | Responder por voz las consultas de sensores leyendo `reported` del Thing vinculado, solo con datos de ≤ 180 s, y distinguir un dato desactualizado de uno ausente. | [`sensor_handlers.py`](../lambda/handlers/sensor_handlers.py), [`ShadowService.get_reported_fields`](../lambda/services/shadow_service.py#L38) |
| RF5 | Abrir y cerrar la barrera por voz escribiendo en `desired`. | [`barrier_handlers.py`](../lambda/handlers/barrier_handlers.py), [`set_barrier`](../lambda/services/shadow_service.py#L79) <!-- PENDIENTE (Carlos, en la entrega): hoy escribe desired.barrera (V1). Si Henry pasa a orden_barrera (V2), actualizar el enlace (O1). --> |
| RF6 | Responder el estado reportado de la barrera. | [`EstadoBarreraHandler`](../lambda/handlers/barrier_handlers.py#L27) |
| RF7 | Vincular usuario ↔ Thing con PIN temporal (300 s, 3 intentos) que persiste entre sesiones. | [`binding_handlers.py`](../lambda/handlers/binding_handlers.py), [`dynamodb_service.py`](../lambda/services/dynamodb_service.py) |
| RF8 | Resolver el Thing por `context.System.user.userId` y guiar al usuario si no hay vinculación. | [`bound_device()`](../lambda/handlers/common.py#L13) |
| RF9 | Validar que el Thing exista y permitir cambiar y eliminar la vinculación por voz. | [`CambiarVinculacionHandler`, `DesvincularParqueoHandler`](../lambda/handlers/binding_handlers.py#L30) |
| RF10 | Disparar la regla `SmartParkHistoryIngest` con cada mensaje de `smartpark/+/history/v1` e invocar `SmartParkHistoryProcessor`. | [`iot-rule.example.json`](../aws/history/iot-rule.example.json), [`HistoryPublisher::publish()`](../src/HistoryPublisher.cpp#L135) |
| RF11 | Validar tipos, rangos y coherencia; descartar los eventos inválidos sin guardarlos; agregar `thingName`, `schemaVersion` y `receivedAt`; guardar `sample` y `occupancy_changed` en `SmartParkHistory` sin duplicados por `eventId`. | [`validate_event()`](../lambda/history_lambda_function.py#L87), [`lambda_handler`](../lambda/history_lambda_function.py#L115) |
| RF12 | Registrar cada cambio de la barrera (`barrier_changed`) con su origen: `voz`, `edge`, `nube` o `legado`. | [`HistoryPublisher::observeBarrier()`](../src/HistoryPublisher.cpp#L81), [`validate_barrier()`](../lambda/history_lambda_function.py#L74) <!-- PENDIENTE (Henry, antes de las pruebas): la skill escribe V1 y el firmware registra la voz como "legado" (O1). --> |
| RF13 | Lógica automática en el Edge (reglas E1–E6, detalle abajo). | [`Parking`](../src/Parking.cpp), [`AutomaticBarrier`](../include/AutomaticBarrier.h), [`applyPending()`](../src/AwsIoTManager.cpp#L29), [`loop()`](../src/main.cpp#L142), [`ParkingDisplay::update()`](../src/ParkingDisplay.cpp#L50) |
| RF14 | Reportar `modo` y `parametros_auto.antirrebote_ir_ms` en `reported`, y consultarlos y cambiarlos por voz a través de `desired`. | [`parking_handlers.py`](../lambda/handlers/parking_handlers.py), [`set_mode`, `set_debounce`](../lambda/services/shadow_service.py#L84), [`applyDesired()`](../src/AwsIoTManager.cpp#L296) |
| RF15 | Reemplazado por RF17 (los mockups de la P4 se implementaron en Power BI). | — |
| RF16 | Sin red guardada o si la red guardada falla durante 15 s, abrir el portal `SmartPark-Config` (WPA2, 180 s). Guardar en NVS solo un perfil que logró conectarse. Reintentar la red guardada cada 30 s. Reabrir el portal sin reprogramar (`WIFI_CONFIG`, `WIFI_RESET CONFIRM`). El control local sigue activo durante el portal. | [`WifiProvisioning::begin()`](../src/WifiProvisioning.cpp#L21), [`step()`](../src/WifiProvisioning.cpp#L115), [`saveConnectedProfile()`](../src/WifiProvisioning.cpp#L99), [`AwsIoTManager::networkStep()`](../src/AwsIoTManager.cpp#L189), [`SerialCommands.h`](../include/SerialCommands.h) <!-- PENDIENTE (Henry, antes de las pruebas): pulsador de reapertura (ver 1.2). --> |
| RF17 | Reporte en Power BI con datos reales de `SmartParkHistory`, filtros por *Thing* (`DimDispositivo`) y por rango de fechas (`DimCalendario`), e indicadores de ocupación, saturación, permanencia, aperturas por origen y calidad de datos. | [`SmartPark_Reportes.pbix`](../reports/powerbi/SmartPark_Reportes.pbix), [`modelo-y-tablas-powerbi.md`](../reports/powerbi/modelo-y-tablas-powerbi.md), [`medidas-smartpark.tmdl`](../reports/powerbi/medidas-smartpark.tmdl) <!-- PENDIENTE (Isabella, con los datos de mañana): hoy el reporte usa 84 eventos de la P4 (19–22 nov) sin origen "voz". Isabella regenera el reporte con datos del Proyecto Final. --> |
| RF18 | Exportar `SmartParkHistory` a CSV con `DescribeTable` y `Query` por `thingName` y rango de `occurredAt`, con un perfil de solo lectura, y cargarlo en Power BI con Power Query. Frecuencia de actualización declarada en RNF14. | [`export_history.py`](../reports/powerbi/export_history.py#L74), [`powerquery-transformaciones.pq`](../reports/powerbi/powerquery-transformaciones.pq), [README](../reports/powerbi/README.md) |
| RF19 | Atender las observaciones de la revisión de la P4, con acción y evidencia. | [Sección 6](#6-atención-de-observaciones-de-la-práctica-4-rf19) |

**Reglas del Edge (RF13).** Todas corren en el ESP32, también sin conexión.

| Regla | Comportamiento | Cambio respecto a la P4 | Implementación |
|---|---|---|---|
| E1 | Indicar cada plaza con su LED y mostrar `Libres:x/4 Oc:y` en la fila 0 de la LCD. | Sin cambios. | [`Parking::update()`](../src/Parking.cpp#L35), [`ParkingDisplay::update()`](../src/ParkingDisplay.cpp#L50) |
| E2 | En `automatico`, bloquear toda apertura (voz, Serial o automática) si no hay una plaza confirmada libre, y mostrar `APERTURA BLOQ.`. | Sin cambios. | [`openingBlocked()`](../include/Parking.h#L15), [`applyPending()`](../src/AwsIoTManager.cpp#L44) |
| E3 | Un cierre explícito (voz o Serial), en cualquier modo, solo se ejecuta si el HC-SR04 confirma la entrada libre: 3 lecturas válidas seguidas de ausencia (≥ 18 cm). Si no, la orden queda `bloqueada`. | **Modificada en [`e7be530`](https://github.com/ciriarte-dev/smartpark-iot-final-project/commit/e7be530).** En la P4 el cierre explícito se aceptaba siempre. Ahora se evita bajar el brazo con un vehículo en la entrada. | [`applyPending()`](../src/AwsIoTManager.cpp#L44), [`main.cpp`](../src/main.cpp#L96), [`entranceClear()`](../include/AutomaticBarrier.h#L44) |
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

Los diagramas que cambian respecto a la P4 están en [`diagrams/proyecto-final/`](diagrams/proyecto-final/), con su fuente `.mmd` o `.html`. Los que no cambian se enlazan desde su ubicación original.

### 2.1 Diagrama de bloques

![Diagrama de bloques del Proyecto Final](diagrams/proyecto-final/01-bloques.png)

Fuente: [`01-bloques.mmd`](diagrams/proyecto-final/01-bloques.mmd). El ESP32 separa el trabajo en dos contextos:
- **`loop()`** lee los sensores, decide (E1–E6) y acciona.
- **La tarea FreeRTOS `smartpark-aws`** es la única que usa la radio WiFi: ejecuta el portal (`WifiProvisioning`), MQTT y el histórico.

Se comunican por colas de un elemento y por una solicitud atómica de WiFi ([`requestWifiConfiguration()`](../src/AwsIoTManager.cpp#L94)). Así, una red lenta o el portal abierto nunca detienen la lógica local. Respecto a la P4 se agregan `AutomaticBarrier` en `loop()`, el portal con su espacio NVS propio (`smartpark-wifi`) y los comandos `WIFI_*`.

### 2.2 Diagrama de arquitectura

![Arquitectura del Proyecto Final](diagrams/proyecto-final/02-arquitectura.png)

Fuente: [`02-arquitectura.html`](diagrams/proyecto-final/02-arquitectura.html). Hay tres flujos:
- **Control:** Alexa → `SmartParkAlexaBackend` → Shadow → ESP32.
- **Histórico:** ESP32 → `smartpark/+/history/v1` → `SmartParkHistoryIngest` → `SmartParkHistoryProcessor` → `SmartParkHistory`.
- **Reportes (nuevo):** `SmartParkHistory` → [`export_history.py`](../reports/powerbi/export_history.py) → CSV → Power BI.

Los dos primeros solo se encuentran en AWS IoT Core. El de reportes sale de AWS con un perfil de solo lectura y nunca escribe en las tablas ni en el Shadow (RF18, 2.13).

### 2.3 Diagrama de circuito

![Circuito de la Práctica 4](diagrams/03-circuito.png)

El circuito de la P4 sigue vigente según el repositorio ([informe de la P4, §2.3](informe-practica-4.md#23-diagrama-de-circuito); pines en [`config.example.h`](../include/config.example.h#L42-L75)):
- el SG90 se alimenta desde el pin 3V3 del ESP32;
- no hay pulsador de reapertura del portal.

**Montaje de la P4** ([`foto-circuito-protoboard.jpeg`](evidencias/montaje/foto-circuito-protoboard.jpeg)): ESP32 alimentado por USB; HC-SR04 en la protoboard izquierda; IR y LEDs de las plazas en la derecha; LCD y servo cableados aparte. La LCD muestra el formato de texto anterior al actual (`Ocup:1 Libres:3`).

<img src="evidencias/montaje/foto-circuito-protoboard.jpeg" alt="Montaje en protoboard de la Práctica 4" width="520">

<!-- PENDIENTE (Henry, antes de las pruebas): confirmar el montaje final. 1) Alimentación del servo (fuente de 5 V propia, masa común y capacitor; O3). 2) Pulsador de reapertura del portal y su GPIO, si se agrega. 3) Foto del prototipo final en docs/evidencias/montaje/. Si algo cambia: copia en docs/diagrams/proyecto-final/03-circuito.excalidraw y su PNG. -->

### 2.4 Diagramas de clases

**Firmware.**

![Clases del firmware](diagrams/proyecto-final/04-clases-firmware.png)

Fuente: [`04-clases-firmware.mmd`](diagrams/proyecto-final/04-clases-firmware.mmd). Clases nuevas respecto a la P4:
- **`AutomaticBarrier`** ([`AutomaticBarrier.h`](../include/AutomaticBarrier.h)): máquina de estados de E3, E5 y E6. Solo lee el sensor y la ocupación, y pide movimientos a `BarrierServo`.
- **`WifiProvisioning`** ([`WifiProvisioning.h`](../include/WifiProvisioning.h)): encapsula WiFiManager y el perfil en NVS. La usa solo `AwsIoTManager`, desde la tarea de red.

**Lambdas.** Sin cambios respecto a la P4: [diagrama de clases de las Lambdas](diagrams/05-clases-lambdas.png) ([informe de la P4, §2.4.2](informe-practica-4.md#242-funciones-lambda)).

### 2.5 Diagramas de secuencia

| Caso | Diagrama | Cambio respecto a la P4 |
|---|---|---|
| Consulta de un sensor por voz | [06](diagrams/06-secuencia-consulta.png) | Sin cambios |
| Orden de barrera por voz | [07 actualizado](diagrams/proyecto-final/07-secuencia-comando.png) | Agrega el bloqueo del cierre (E3) |
| Cambio de modo por voz | [07b](diagrams/07b-secuencia-modo.png) | Sin cambios |
| Almacenamiento de un dato | [08](diagrams/08-secuencia-almacenamiento.png) | Sin cambios |
| Edge: indicación de plaza (E1) | [09](diagrams/09-secuencia-edge-plaza.png) | Sin cambios |
| Edge: bloqueo de apertura (E2) | [10](diagrams/10-secuencia-edge-bloqueo.png) | Sin cambios |
| Edge: apertura y cierre automáticos (E5, E6) | [15](diagrams/proyecto-final/15-secuencia-edge-automatica.png) | Nuevo |
| Configuración de red por portal cautivo (RF16) | [17](diagrams/proyecto-final/17-secuencia-portal.png) | Nuevo (en 2.7) |
| Vinculación usuario ↔ *Thing* con PIN (RF7–RF9) | [18](diagrams/proyecto-final/18-secuencia-vinculacion.png) | Nuevo: la P4 no tenía este diagrama |

![Apertura y cierre automáticos](diagrams/proyecto-final/15-secuencia-edge-automatica.png)

Fuente: [`15-secuencia-edge-automatica.mmd`](diagrams/proyecto-final/15-secuencia-edge-automatica.mmd). Los movimientos de E5 y E6 llegan al histórico con `origin = edge` ([`noteAutomaticMotion()`](../src/AwsIoTManager.cpp#L88)). En la Nube no corre ninguna regla automática (2.6).

**Vinculación con PIN** ([`18-secuencia-vinculacion.mmd`](diagrams/proyecto-final/18-secuencia-vinculacion.mmd)).

![Vinculación con PIN](diagrams/proyecto-final/18-secuencia-vinculacion.png)

- El administrador genera el PIN con [`generate()`](../lambda/administration/pairing_service.py#L20): comprueba que el *Thing* exista y guarda, en una transacción, la ventana del usuario (`PAIRUSER#…`, 3 intentos) y el PIN (`PAIR#…`), ambos con 300 s de vida.
- [`authorize_code()`](../lambda/services/dynamodb_service.py#L60) descuenta un intento **antes** de comparar el PIN, así que un error nunca devuelve el intento.
- [`save_binding()`](../lambda/services/dynamodb_service.py#L107) borra el PIN, guarda `userId → thingName` y consume la ventana en una sola transacción: el mismo PIN no sirve dos veces.

### 2.6 Lógica de control (Edge / Nube)

**Modo de operación** ([`11-estados-control.mmd`](diagrams/proyecto-final/11-estados-control.mmd)). El modo y el antirrebote se guardan en NVS y sobreviven a un reinicio.

![Estados del modo de control](diagrams/proyecto-final/11-estados-control.png)

**Barrera automática** ([`11b-estados-barrera.mmd`](diagrams/proyecto-final/11b-estados-barrera.mmd), [`AutomaticBarrier::update()`](../include/AutomaticBarrier.h#L48)). Una orden explícita o el paso a `manual` dejan la barrera en `EsperandoRearme`, para que la lógica automática no deshaga lo que pidió una persona.

![Estados de la barrera automática](diagrams/proyecto-final/11b-estados-barrera.png)

**Plaza:** sin cambios ([12](diagrams/12-estados-plaza.png)).

**Ubicación de las reglas.** E1–E6 (1.3) corren en el Edge. Las seis dependen solo de datos locales (IR, HC-SR04, posición estimada del servo) y deben cumplirse sin red (RNF10). Llevarlas a la Nube tendría tres costos:
- agregaría un viaje Shadow → regla → Lambda → `desired` → `delta` por decisión;
- crearía una carrera entre el último `reported` y la orden;
- dejaría la barrera sin control justo cuando falla la red.

La Nube se usa para lo que el objeto no puede hacer solo: guardar el histórico y calcular los indicadores de los reportes (2.13). Las reglas de Nube para un uso real están en 8.

**Convivencia de la voz con la lógica automática.**

| Situación | Resultado |
|---|---|
| `automatico` sin plazas libres + *"abrir"* | `bloqueada` (E2); LCD `APERTURA BLOQ.` |
| Cualquier modo + *"cerrar"* con algo en la entrada | `bloqueada` (E3) |
| Orden por voz durante un ciclo automático | La orden se ejecuta y el ciclo automático se cancela (`EsperandoRearme`) |
| Orden Serial y remota en la misma vuelta | Prevalece la Serial ([`applyPending()`](../src/AwsIoTManager.cpp#L38)) |

Alexa responde *"Solicité…"* porque la Lambda no espera al dispositivo. El resultado real queda en `reported.ultima_orden` (A4, sección 6).

### 2.7 Arranque y configuración de red

**Red WiFi (RF16).** Fuente: [`14a-arranque-wifi.mmd`](diagrams/proyecto-final/14a-arranque-wifi.mmd).

![Arranque y configuración de la red WiFi](diagrams/proyecto-final/14a-arranque-wifi.png)

- **Arranque** ([`begin()`](../src/WifiProvisioning.cpp#L21)): lee el perfil de NVS. Si hay uno, se asocia; si no, abre el portal `SmartPark-Config`.
- **Primer fallo de un corte:** si la red guardada no responde en 15 s, se ofrece el portal **una vez por corte** ([`step()`](../src/WifiProvisioning.cpp#L133-L137)). Un corte largo no deja el portal abierto todo el tiempo.
- **Duración del portal:** 180 s; después la red guardada se reintenta cada 30 s.
- **Validación antes de guardar:** el perfil se guarda solo si la red se conectó y tiene IP ([`saveConnectedProfile()`](../src/WifiProvisioning.cpp#L99-L113)). Una clave incorrecta no borra la red anterior.
- **Reapertura sin reprogramar:** `WIFI_CONFIG`, o `WIFI_RESET CONFIRM` para borrar el perfil y abrir el portal.
- **Portal no disponible:** sin una clave AP de 8 a 63 caracteres en `secrets.h`, el portal no se abre ([`openPortal()`](../src/WifiProvisioning.cpp#L75-L78)). Así nunca queda un punto de acceso abierto.

**Secuencia de configuración** ([`17-secuencia-portal.mmd`](diagrams/proyecto-final/17-secuencia-portal.mmd)): del celular al primer GET del Shadow, con el caso de la clave incorrecta.

![Configuración de red por portal cautivo](diagrams/proyecto-final/17-secuencia-portal.png)

WiFiManager prueba la red elegida durante 10 s. Solo si se conecta llama a `saveConfigCallback`, que guarda el perfil ([`begin()`](../src/WifiProvisioning.cpp#L32), [L42](../src/WifiProvisioning.cpp#L42)). Con la clave incorrecta el portal sigue abierto y la red anterior queda intacta. Con la red guardada, la tarea de red reinicia los intentos, sincroniza la hora y conecta MQTT ([`networkStep()`](../src/AwsIoTManager.cpp#L189-L208), [`connectStep()`](../src/AwsIoTManager.cpp#L243-L281)).

**Sesión AWS.** Fuente: [`14b-sesion-aws.mmd`](diagrams/proyecto-final/14b-sesion-aws.mmd).

![Sesión AWS](diagrams/proyecto-final/14b-sesion-aws.png)

- **Conexión:** solo se conecta con WiFi y el portal cerrado ([`connectStep()`](../src/AwsIoTManager.cpp#L243-L281)).
- **Sincronización:** tras conectar, pide el Shadow completo (GET) y aplica el `desired` pendiente (RNF6).
- **Cambio de red:** cierra la sesión, invalida las órdenes en cola y reinicia los intentos ([`networkStep()`](../src/AwsIoTManager.cpp#L189-L208)).
- **Límites:** la espera entre reintentos llega a 300 s (O2); los intentos se suspenden tras 10 sin sincronizar, y la conexión se corta a los 60 min conectados acumulados.

### 2.8 Especificación del documento Shadow

Shadow clásico del Thing `smartpark-grupo9-01`. El ESP32 escribe `reported` ([`report()`](../src/AwsIoTManager.cpp#L476-L542)) y la skill escribe `desired` ([`_update_desired`](../lambda/services/shadow_service.py#L94)). El documento no cambió respecto a la P4.

| Atributo | Tipo | Valores válidos | Sección | Escribe / lee |
|---|---|---|---|---|
| `barrera` | string \| null | `abierta`, `cerrada`; `null` sin posición estimada | reported / desired | ESP32 / skill (V1) |
| `barrera_posicion_estimada` | bool | `true` tras un recorrido completo | reported | ESP32 |
| `distancia_cm` | number \| null | 2–400, 1 decimal; `null` sin lectura válida | reported | ESP32 / skill |
| `vehiculo_detectado` | bool \| null | `true` ≤ 15 cm, `false` ≥ 18 cm, de la misma muestra | reported | ESP32 / skill |
| `slots."1"`…`"4"` | string | `libre`, `ocupado`, `desconocido` | reported | ESP32 / skill |
| `ocupados`, `disponibles`, `capacidad` | int | 0–4 | reported | ESP32 / skill |
| `lleno`, `bloqueo_apertura` | bool | `ocupados == capacidad`; `automatico` y `disponibles == 0` | reported | ESP32 |
| `modo` | string | `manual`, `automatico` | reported / desired | ESP32 / skill |
| `parametros_auto.antirrebote_ir_ms` | int | 50–1000 | reported / desired | ESP32 / skill |
| `ultima_orden` | objeto | `id`, `objetivo`, `origen` (`voz`, `nube`, `edge`, `legado`), `resultado` (`aceptada`, `bloqueada`, `vencida`, `no_disponible`) | reported | ESP32 |
| `orden_barrera` | objeto | `id` (1–32 `[A-Za-z0-9_-]`), `objetivo`, `origen` (`voz`/`nube`), `solicitada_ms`, `vence_s` (≤ 30 s) | desired | cliente V2 ([`applyDesired()`](../src/AwsIoTManager.cpp#L327-L355)) |

Ejemplos de `desired` (skill) y `reported`:

```json
{"state": {"desired": {"barrera": "cerrada"}}}
{"state": {"desired": {"modo": "automatico"}}}
{"state": {"reported": {"barrera": "abierta", "barrera_posicion_estimada": true,
  "slots": {"1": "ocupado", "2": "libre", "3": "libre", "4": "libre"},
  "ocupados": 1, "disponibles": 3, "capacidad": 4, "modo": "automatico",
  "lleno": false, "bloqueo_apertura": false, "parametros_auto": {"antirrebote_ir_ms": 120},
  "ultima_orden": {"id": null, "objetivo": "cerrada", "origen": "legado", "resultado": "bloqueada"},
  "distancia_cm": 9.8, "vehiculo_detectado": true}}}
```

El último ejemplo es un cierre por voz bloqueado por E3: hay un vehículo a 9,8 cm de la entrada.

**Reglas de aplicación de `desired`.**
- El firmware ordena las respuestas por `version` y descarta una orden de barrera con más de 30 s (E4).
- Para el formato V1, que usa la skill, la orden se identifica por `metadata.barrera.timestamp` y se registra con origen `legado` ([`applyDesired()`](../src/AwsIoTManager.cpp#L327-L363)).
- Pasar la skill a V2 (`orden_barrera`, origen `voz`) es O1.

### 2.9 Modelo de datos de DynamoDB

![Modelo de datos](diagrams/13-modelo-datos.png)

El modelo no cambió respecto a la P4 ([`13-modelo-datos.mmd`](diagrams/13-modelo-datos.mmd), [informe de la P4, §2.8](informe-practica-4.md#28-modelo-de-datos-de-dynamodb)).

- **`SmartParkBindings`:** clave de partición `userId`. Guarda vinculaciones, PIN y ventanas de intentos.
- **`SmartParkHistory`** ([`table.example.json`](../aws/history/table.example.json), bajo demanda):
  - clave de partición `thingName`;
  - clave de ordenamiento `eventKey = occurredAt (13 dígitos) # eventId`: ordena por tiempo y no admite duplicados;
  - atributos `eventId`, `occurredAt`, `receivedAt`, `eventType`, `origin`, `schemaVersion` y el mapa `data`.

**Patrones de acceso y uso en los reportes.**

| # | Patrón | Operación | Clave / condición | Uso |
|---|---|---|---|---|
| P1 | Guardar sin duplicar | `PutItem` | `attribute_not_exists(thingName) AND attribute_not_exists(eventKey)` | `SmartParkHistoryProcessor` |
| P2 | Eventos de un Thing en un rango | `Query` | `thingName = :t AND eventKey BETWEEN :desde# AND :hasta#~` | `export_history.py` (todas las páginas de 2.13) |
| P3 | Último estado del objeto | `Query` | `thingName = :t`, `ScanIndexForward = false`, `Limit = 1` | Diagnóstico |
| P4 | Thing de un usuario | `GetItem` en `SmartParkBindings` | `userId = :u` | Skill |

Los reportes usan **un único patrón (P2)**: el script baja el rango completo y Power Query reparte los eventos por tipo (`eventos`, `ocupacion`, `barrera`, `muestras`). Leer una vez por Thing y rango cuesta menos que una consulta filtrada por cada indicador. No hace falta un índice secundario, porque los reportes siempre filtran por un Thing (el GSI que propuso la P4 quedó justificado como no aplicado: fila A3 de la sección 6).

### 2.10 Reglas de AWS IoT y funciones Lambda

**Regla `SmartParkHistoryIngest`** ([`iot-rule.example.json`](../aws/history/iot-rule.example.json), SQL `2016-03-23`):

```sql
SELECT topic(2) AS thingName, topic(4) AS schemaVersion, eventId, occurredAt, eventType, origin, data,
       timestamp() AS receivedAt
FROM 'smartpark/+/history/v1'
```

**Detalles de la regla.**
- **Acción:** invoca `SmartParkHistoryProcessor`, con permiso `lambda:InvokeFunction` limitado a la regla ([`iot-invoke-permission.example.json`](../aws/history/iot-invoke-permission.example.json)).
- **Origen del `thingName`:** sale del tópico, y la política del dispositivo solo le permite publicar en su propio tópico ([`device-publish-policy.example.json`](../aws/history/device-publish-policy.example.json)). Un Thing no puede escribir el histórico de otro.

| Lambda | Responsabilidad | Disparador | Permisos |
|---|---|---|---|
| `SmartParkAlexaBackend` | Consultas, órdenes, modo, antirrebote y vinculación | Alexa Skills Kit | [`alexa-execution-policy.example.json`](../lambda/iam/alexa-execution-policy.example.json) |
| `SmartParkHistoryProcessor` | Validar ([`validate_event()`](../lambda/history_lambda_function.py#L87)), enriquecer y guardar | Regla `SmartParkHistoryIngest` | [`processor-execution-policy.example.json`](../aws/history/processor-execution-policy.example.json) (`PutItem` sobre una tabla) |
| `SmartParkPairingAdmin` | Generar el PIN de vinculación | Invocación manual de un operador | [`admin-execution-policy.example.json`](../lambda/iam/admin-execution-policy.example.json) |

**Por qué tres funciones separadas:**
- **frecuencia:** el procesador se invoca por cada evento y la skill solo cuando alguien habla;
- **permisos:** ninguna función puede hacer el trabajo de otra.

El Proyecto Final no agrega Lambdas. El acceso de los reportes es un script local de solo lectura (2.13), no una función en la Nube.

### 2.11 Política de reporte

| Canal | Cuándo publica | Límite en el código | Razón |
|---|---|---|---|
| Shadow, clase `Control` | Tras ejecutar o rechazar una orden, o aplicar modo / antirrebote | Reserva de 200 solicitudes/día (`AWS_RESERVED_CONTROL_UPDATES`) | El usuario espera la confirmación |
| Shadow, clase `Sensor` | Cambio de plaza, de presencia (3 muestras) o Δ distancia ≥ 10 cm | Separación mínima de 10 s, salvo presencia | Refleja cambios sin saturar la cuota |
| Shadow, clase `Periodic` | 30 s sin cambios (`AWS_REPORT_INTERVAL_MS`) | ≤ 800 ordinarias/día | Mantiene `reported` dentro de los 180 s que acepta la skill |
| Shadow `get` | Al conectar o reconectar | Usa la reserva | Recupera el `desired` pendiente |
| Histórico | Cada transición de plaza o barrera, más una muestra cada 300 s | ≤ 1 publicación cada 10 s; cola en RAM de 8 + 16 + 1 eventos | Los reportes necesitan cada transición; las muestras muestran la cobertura |

Constantes en [`config.example.h`](../include/config.example.h#L97-L121). El Shadow guarda el **estado actual**, que es lo que consulta Alexa. El tópico del histórico guarda la **secuencia de cambios**, que es lo que necesitan los reportes. Con 30 ingresos por plaza al día y 40 movimientos de barrera, el histórico suma ≈ 570 eventos/día por Thing (costo en 5.7).

**Por qué 30 s y 300 s.**
- La skill acepta datos de hasta 180 s. Con un respaldo cada 30 s, `reported` se renueva 6 veces dentro de esa ventana, así que Alexa sigue respondiendo aunque se pierdan 5 publicaciones seguidas.
- En la sesión de demo (60 min, `AWS_DEMO_MAX_CONNECTED_MS`) el respaldo suma 120 solicitudes, por debajo de las 800 ordinarias del día ([`config.example.h`](../include/config.example.h#L96-L103)).
- La muestra del histórico cada 300 s da 288 puntos por día y Thing: alcanza para la cobertura de las páginas 4 y 6 de los reportes (2.13) sin llenar la tabla de lecturas repetidas.

### 2.12 Diseño de la skill de Alexa

Invocación: **`parqueo inteligente`** (es-US), modelo [`es-US.smartpark-v2.final.json`](../alexa/es-US.smartpark-v2.final.json). El modelo no cambió respecto a la P4: 16 intents propios más `AMAZON.HelpIntent`, `CancelIntent`, `StopIntent` y `NavigateHomeIntent`.

| Grupo | Intents (slot) | Acción en el Shadow o la tabla |
|---|---|---|
| Plazas | `ConsultarDisponiblesIntent`, `ConsultarOcupadosIntent`, `ConsultarEstacionamientoIntent` (`espacio`, 1–4) | Lee `disponibles`, `ocupados`, `slots.<n>` |
| Sensor de entrada | `ConsultarDistanciaIntent`, `ConsultarVehiculoIntent` | Lee `distancia_cm`, `vehiculo_detectado` (≤ 180 s) |
| Barrera | `AbrirBarreraIntent`, `CerrarBarreraIntent`, `EstadoBarreraIntent` | Escribe `desired.barrera` (V1); lee `reported.barrera` |
| Modo y parámetro (RF14) | `ConsultarModoIntent`, `ActivarModoAutomaticoIntent`, `ActivarModoManualIntent`, `ConsultarAntirreboteIntent`, `CambiarAntirreboteIntent` (`milisegundos`, 50–1000) | Lee y escribe `modo` y `parametros_auto.antirrebote_ir_ms` |
| Vinculación | `VincularParqueoIntent`, `CambiarVinculacionIntent` (`codigo`, 4 dígitos), `DesvincularParqueoIntent` | `SmartParkBindings` |

La lista de frases está en el [README](../README.md#ejemplos-de-frases-de-alexa). Un valor fuera de rango se rechaza en la Lambda sin escribir el Shadow ([`number_slot()`](../lambda/handlers/parking_handlers.py#L9)).

### 2.13 Diseño de reportes y dashboards

**Herramienta: Power BI Desktop.**

| Alternativa | Por qué no |
|---|---|
| Amazon QuickSight | Licencia por usuario y acceso a la cuenta de AWS para cada lector. Para un solo parqueo, el costo no se justifica. |
| Grafana | Necesita un servidor y un conector a DynamoDB con credenciales guardadas en él. |
| Jupyter Notebooks | Bueno para análisis, pero el administrador no filtra ni explora sin programar. |
| Artefacto de Claude | No puede leer DynamoDB sin exponer credenciales en la página. |

Power BI no necesita servidor y trabaja sobre CSV. Ofrece filtros sincronizados por página, y DAX permite calcular tiempos entre eventos (permanencia, saturación, tiempo de apertura). Ninguna credencial de AWS entra en el archivo `.pbix`: solo lee los CSV que deja el exportador.

**Flujo de datos (RF18).** Fuente: [`16-flujo-reportes.mmd`](diagrams/proyecto-final/16-flujo-reportes.mmd).

![Flujo de datos hacia los reportes](diagrams/proyecto-final/16-flujo-reportes.png)

1. [`export_history.py`](../reports/powerbi/export_history.py) llama a `DescribeTable` y `Query` (patrón P2) con un perfil de solo lectura. Usa `Scan` solo si se pasa `--allow-scan`.
2. El script escribe cuatro CSV más `resumen.json` (fuente, ventana y conteos de la exportación).
3. [Power Query](../reports/powerbi/powerquery-transformaciones.pq) tipa las columnas y convierte la hora a Bolivia.
4. El [modelo DAX](../reports/powerbi/dax-modelo-smartpark.dax) construye las dimensiones (`DimDispositivo`, `DimCalendario`, `DimHora`, `DimPlaza`, `DimOrigen`) y los hechos analíticos (`FactEstadoParqueo`, `FactOcupacionPlaza`, `FactEstancias`, `FactCiclosBarrera`). Detalle de las tablas en [`modelo-y-tablas-powerbi.md`](../reports/powerbi/modelo-y-tablas-powerbi.md).

La frecuencia de actualización se declara en RNF14.

**Filtros (RF17).** Las 6 páginas tienen segmentadores sincronizados por `thingName` (`DimDispositivo`) y por rango de fechas (`DimCalendario`).

| Página | Indicadores | Decisión que apoya | Datos (patrón P2 + filtro) |
|---|---|---|---|
| 1 · Resumen ejecutivo | Eventos por día, transiciones, aperturas y cierres, % por origen, vigencia de la exportación | Saber si el parqueo se usa y si los datos están al día antes de decidir | `eventos` + `resumen.json` |
| 2 · Ocupación por plaza y hora (M1) | % de tiempo ocupado por plaza y franja horaria, hora pico, plaza más usada | Horarios de mayor demanda, tarifas por hora, revisar un sensor IR con datos anómalos | `ocupacion` (`occupancy_changed`) + `muestras` |
| 3 · Barrera por origen (M2) | Aperturas por día y origen (`voz`, `edge`, `legado`, `nube`); tiempo abierta por origen | Cuánto se usa la voz frente a la operación local; si la barrera queda abierta demasiado tiempo | `barrera` (`barrier_changed`) |
| 4 · Saturación (M3) | Minutos con el parqueo lleno, minutos con bloqueo activo, episodios de lleno, vehículos en la entrada con el parqueo lleno | Si la capacidad alcanza o hace falta ampliar | `ocupacion` + `muestras` (`disponibles`, `modo`, `vehiculo_detectado`) |
| 5 · Permanencia (M4) | Permanencia media, mediana y P95 por plaza; rotación; últimas estancias | Tiempo máximo de estadía y tarifas por tramo | Pares `libre → ocupado → libre` de `ocupacion` |
| 6 · Calidad de datos | Integridad por `bootId` / `seq`, latencia `receivedAt − occurredAt`, regularidad de las muestras | Confiar o no en los indicadores; detectar reinicios y pérdidas | `eventos` |

![Página 4 del reporte: saturación](evidencias/proyecto-final/reportes/pagina-4.png)

Página 4 (saturación) exportada del [PDF](../reports/powerbi/SmartPark_Reportes.pdf). Muestra los **datos de la P4** (84 eventos del 19 al 22 de noviembre); las 6 páginas están en 9.6. <!-- PENDIENTE (Isabella, con los datos de mañana): regenerar el reporte con los datos del Proyecto Final, exportar el PDF y reemplazar las capturas. -->

**Límites del diseño.**
- Las aperturas rechazadas no se cuentan en la página 4, porque el firmware no publica `order_rejected` (O6).
- Las órdenes por voz aparecen como `legado` mientras la skill use el formato V1 (O1).

## 3. Desarrollo e Implementación

### 3.1 Estructura del código

**Firmware.** C++ con Arduino sobre PlatformIO (`esp32doit-devkit-v1`). Las bibliotecas están fijadas en [`platformio.ini`](../platformio.ini): ESP32Servo 1.1.2, PubSubClient 2.8, ArduinoJson 6.21.5 y WiFiManager en el commit `d82d0a1`. Hay una clase por responsabilidad, con la declaración en `include/` y la implementación en `src/`.

| Archivo | Responsabilidad | Cambio en el Proyecto Final |
|---|---|---|
| [`src/main.cpp`](../src/main.cpp) | `setup()` / `loop()`, comandos Serial | Integra `AutomaticBarrier`, E3 para la Serial y los comandos `WIFI_*` |
| [`include/AutomaticBarrier.h`](../include/AutomaticBarrier.h) | E3, E5, E6 (2.6) | Nuevo |
| [`src/WifiProvisioning.cpp`](../src/WifiProvisioning.cpp) | Portal cautivo y perfil de red (3.2) | Nuevo |
| [`src/AwsIoTManager.cpp`](../src/AwsIoTManager.cpp) | Tarea de red: WiFi, NTP, MQTT/TLS, Shadow, cuota y órdenes | Usa `WifiProvisioning`; `applyPending()` recibe el estado de la entrada (E3) |
| [`src/Parking.cpp`](../src/Parking.cpp) | IR, antirrebote, conteos, LEDs y modo (E1, E2) | Agrega `hasConfirmedFreeSlot()` |
| [`src/BarrierServo.cpp`](../src/BarrierServo.cpp) | Servo SG90 y posición estimada | Agrega las trazas `SERVO inicio` y `SERVO fin_estimado` con `t_ms`, que sirven para medir RNF4 y RNF9 desde el log serie |
| [`src/UltrasonicSensor.cpp`](../src/UltrasonicSensor.cpp), [`src/ParkingDisplay.cpp`](../src/ParkingDisplay.cpp) | HC-SR04 y LCD | Sin cambios |
| [`src/HistoryPublisher.cpp`](../src/HistoryPublisher.cpp), [`include/ShadowBudget.h`](../include/ShadowBudget.h) | Histórico y cuota del Shadow | Sin cambios |
| [`include/SerialCommands.h`](../include/SerialCommands.h) | Analizador de comandos sin memoria dinámica | Agrega `WIFI_CONFIG`, `WIFI_STATUS` y `WIFI_RESET CONFIRM` |
| [`include/config.example.h`](../include/config.example.h), [`include/secrets.example.h`](../include/secrets.example.h) | Plantillas sin secretos | `secrets.example.h` agrega `WIFI_CONFIG_AP_PASSWORD` vacía |

**Fragmentos clave.**
- **Una sola versión de cada regla.**
  - E2 es una sola expresión, [`openingBlocked()`](../include/Parking.h#L15): la usan la orden remota ([`applyPending()`](../src/AwsIoTManager.cpp#L44)), la Serial ([`main.cpp`](../src/main.cpp#L93)), la apertura automática ([`AutomaticBarrier.h`](../include/AutomaticBarrier.h#L97)), la LCD y `reported.bloqueo_apertura`.
  - E3 usa siempre [`entranceClear()`](../include/AutomaticBarrier.h#L44), que exige 3 lecturas válidas seguidas de ausencia y que la última no esté vencida.
- **Muestreo del HC-SR04.** `AutomaticBarrier::sample()` corre una vez por medición nueva (cada 500 ms), no en cada vuelta de `loop()` ([`main.cpp`](../src/main.cpp#L147-L152)). Así, "3 lecturas" son 3 mediciones reales y no la misma medición leída 3 veces.
- **Prioridad de órdenes.** En cada vuelta de `loop()` se aplica primero la configuración remota, después la orden Serial (que gana sobre la remota) y al final la lógica automática. Esta recibe `explicitOrder` para no deshacer una orden de una persona ([`main.cpp`](../src/main.cpp#L161-L171)).
- **Sin bloqueos de la lógica local.** `loop()` publica su instantánea con `xQueueOverwrite` y nunca espera a la red. WiFiManager corre en modo no bloqueante dentro de la tarea `smartpark-aws` ([`AwsIoTManager::begin()`](../src/AwsIoTManager.cpp#L22-L27)).
- **Heredado de la P4 sin cambios:** antirrebote de los IR, cuota del Shadow, trazas `AWS Shadow TX/RX` y publicador del histórico ([informe de la P4, §3.1](informe-practica-4.md#31-estructura-del-código)).

**Convenciones y buenas prácticas.**
- Todas las constantes de pines, tiempos y límites están en `config.h`, con `static_assert` que impiden compilar valores incoherentes ([`config.example.h`](../include/config.example.h#L89-L116)).
- El analizador de comandos no usa `String` ni memoria dinámica ([`SerialCommands.h`](../include/SerialCommands.h#L5)).
- Las pruebas host compilan el firmware con `-Wall -Wextra -Werror -pedantic` ([`run_host_tests.sh`](../test/run_host_tests.sh#L6)): un aviso del compilador hace fallar PA-02.
- Las clases dependen de interfaces mínimas (`AutomaticBarrier` no conoce MQTT; `WifiProvisioning` no conoce el Shadow), lo que permite probarlas con dobles (PA-02, 4.5).

**Lambdas (Python 3.13, funcional y separado por responsabilidad).**

| Paquete | Archivos | Responsabilidad |
|---|---|---|
| `SmartParkAlexaBackend` | [`lambda_function.py`](../lambda/lambda_function.py), [`handlers/`](../lambda/handlers/), [`services/`](../lambda/services/) | Validación del sobre de Alexa, intents, Shadow y vinculación |
| `SmartParkHistoryProcessor` | [`history_lambda_function.py`](../lambda/history_lambda_function.py) | Validación y `PutItem` condicional |
| `SmartParkPairingAdmin` | [`admin_lambda_function.py`](../lambda/admin_lambda_function.py), [`administration/`](../lambda/administration/) | Generación del PIN |

Las Lambdas no cambiaron respecto a la P4. Puntos que la defensa suele preguntar:
- Un dato ausente se distingue de uno desactualizado (más de 180 s): [`get_reported_fields`](../lambda/services/shadow_service.py#L38-L77).
- Los límites del antirrebote (50–1000 ms) están declarados junto a una nota que pide mantenerlos iguales a los del firmware ([`shadow_service.py`](../lambda/services/shadow_service.py#L11-L13)).
- Cada llamada a AWS tiene un solo intento, con 0,5 s de conexión y 1 s de lectura ([`runtime.py`](../lambda/services/runtime.py#L41)).

**Reportes.** El código y la configuración están en [`reports/powerbi/`](../reports/powerbi/) (3.5).

### 3.2 Portal cautivo (WiFiManager)

| Aspecto | Implementación |
|---|---|
| Biblioteca | WiFiManager `tzapu`, commit `d82d0a1`, fijado en [`platformio.ini`](../platformio.ini#L15) |
| Modo | No bloqueante (`setConfigPortalBlocking(false)`) y procesado solo en la tarea de red ([`step()`](../src/WifiProvisioning.cpp#L115-L125)), así que IR, LCD y servo siguen funcionando |
| Punto de acceso | `SmartPark-Config` con WPA2. La clave es `WIFI_CONFIG_AP_PASSWORD` (8–63 caracteres), en `secrets.h` local; sin ella el portal no se abre ([`openPortal()`](../src/WifiProvisioning.cpp#L72-L85)) |
| Superficie del portal | Menú reducido a `wifi` y `exit`; las rutas `/restart`, `/erase`, `/update` y `/u` responden 403; la contraseña no se muestra ([`begin()`](../src/WifiProvisioning.cpp#L25-L41)). Desde el portal no se puede reiniciar, borrar ni actualizar el firmware |
| Persistencia | Un único registro `profile` (SSID de 33 B y clave de 65 B) en el espacio NVS `smartpark-wifi` ([`begin()`](../src/WifiProvisioning.cpp#L44-L50)). `WiFi.persistent(false)`: el controlador no guarda su propia copia |
| Validación | El perfil se guarda solo si la red se conectó y tiene IP ([`saveConnectedProfile()`](../src/WifiProvisioning.cpp#L99-L113)) |
| Tiempos | Asociación 15 s, portal 180 s, reintento 30 s y prueba de la red elegida 10 s ([`WifiProvisioning.cpp`](../src/WifiProvisioning.cpp#L10-L12), [L32](../src/WifiProvisioning.cpp#L32)) |
| Reapertura | `WIFI_CONFIG` y `WIFI_RESET CONFIRM` por Serial ([`main.cpp`](../src/main.cpp#L117-L119)). La tarea de red cierra la sesión MQTT antes de abrir el portal ([`networkStep()`](../src/AwsIoTManager.cpp#L189-L198)) |

**Parámetros propios.** El portal no agrega ninguno. El código de vinculación ya se resuelve con el PIN temporal de la skill (RF7). El endpoint y los certificados no deben poder cambiarse desde una página HTTP dentro del AP.

**Reapertura sin USB.** Hoy no hay pulsador. Si la red guardada falla, el portal se vuelve a ofrecer solo; para cambiar de red mientras la anterior funciona hace falta el USB. <!-- PENDIENTE (Henry, antes de las pruebas): si se agrega el pulsador, documentar el GPIO y el código aquí y en 2.3; si no, mantener esta justificación. -->

Pruebas host del portal con dobles de WiFiManager y NVS: [`test/host/test_aws.cpp`](../test/host/test_aws.cpp) (PA-02).

### 3.3 Configuraciones de AWS y permisos

Las plantillas usan los marcadores `<REGION>` / `<ACCOUNT_ID>` ([`aws/history/`](../aws/history/)) o `REEMPLAZAR_ACCOUNT_ID` ([`lambda/iam/`](../lambda/iam/), [`aws-iot-policy.example.json`](aws-iot-policy.example.json)). Los recursos no cambiaron respecto a la P4 ([informe de la P4, §3.2](informe-practica-4.md#32-configuraciones-en-aws-y-permisos-asignados)).

| Recurso | Configuración |
|---|---|
| Thing y certificados | `smartpark-grupo9-01`; X.509 y Amazon Root CA 1 en `include/secrets.h`, excluido por [`.gitignore`](../.gitignore) |
| Política del dispositivo | [`aws-iot-policy.example.json`](aws-iot-policy.example.json) (Shadow) + [`device-publish-policy.example.json`](../aws/history/device-publish-policy.example.json) (histórico) |
| Regla | `SmartParkHistoryIngest` (2.10) |
| Lambdas | Python 3.13, x86_64, 128 MB; *timeout* de 10 s en la skill y la administración ([`lambda/README.md`](../lambda/README.md)) |
| Tablas | `SmartParkBindings` (PK `userId`), `SmartParkHistory` ([`table.example.json`](../aws/history/table.example.json)) |
| Roles | Confianza `lambda.amazonaws.com` ([`execution-role-trust.example.json`](../lambda/iam/execution-role-trust.example.json)) y una política por Lambda |

**Mínimo privilegio (plantillas versionadas).**

| Principal | Permiso | Alcance |
|---|---|---|
| Certificado del ESP32 | `iot:Connect`; `iot:Publish` en `shadow/get`, `shadow/update` y `smartpark/${iot:Connection.Thing.ThingName}/history/v1`; `iot:Subscribe` / `iot:Receive` en sus 5 tópicos de respuesta | Solo su `clientId` y sus tópicos |
| Regla | `lambda:InvokeFunction` con `SourceArn` y `SourceAccount` | Solo esa regla invoca el procesador |
| `SmartParkHistoryProcessor` | `dynamodb:PutItem`; `logs:CreateLogStream`, `logs:PutLogEvents` | Una tabla y su grupo de logs |
| `SmartParkAlexaBackend` | `dynamodb:Get/Put/Delete/UpdateItem` con `dynamodb:LeadingKeys`; `iot:DescribeThing`, `iot:GetThingShadow`, `iot:UpdateThingShadow`; `iot:DescribeEndpoint` | `SmartParkBindings` por prefijo; el Thing autorizado. `DescribeEndpoint` no admite ARN de recurso (único `*`) |
| `SmartParkPairingAdmin` | `dynamodb:PutItem` con `LeadingKeys` `PAIR#*`, `PAIRUSER#*`; `iot:DescribeThing` | Solo registros de PIN |
| Perfil de los reportes | `dynamodb:DescribeTable`, `dynamodb:Query` | `table/SmartParkHistory`, sin escritura (3.5) |

Las plantillas no tienen `iot:*` ni políticas administradas por AWS. <!-- PENDIENTE (Henry, antes de las pruebas; O4): confirmar que las políticas aplicadas en la consola son estas y quitar AWSIoTFullAccess / AmazonDynamoDBFullAccess; exportarlas sin ID de cuenta a aws/ o lambda/iam/; agregar la plantilla de solo lectura de los reportes (p. ej. reports/powerbi/read-only-policy.example.json). Si se mantiene algún permiso amplio, justificarlo aquí. -->

**Secretos.** El repositorio no contiene certificados, claves privadas, *access keys* ni contraseñas de WiFi (`secrets.h` y `config.h` están en `.gitignore`). Revisión del 2026-12-08 sobre `1cdce`: `git ls-files` no incluye archivos `.pem`, `.key`, `.crt`, `.env`, `include/secrets.h` ni `include/config.h`; el único `secrets.h` versionado es el doble de pruebas [`test/host/aws_fakes/secrets.h`](../test/host/aws_fakes/secrets.h), con los marcadores `test` y `host-test-only`. El único dato real que queda es el endpoint de la plantilla (O13). <!-- PENDIENTE (Henry, antes de las pruebas; O13): include/config.example.h todavía tiene el endpoint real en la línea 16; reemplazarlo por el marcador. -->

### 3.4 Configuraciones de Alexa

| Elemento | Valor |
|---|---|
| Idioma e invocación | Spanish (US) `es-US`, `parqueo inteligente` |
| Modelo | [`es-US.smartpark-v2.final.json`](../alexa/es-US.smartpark-v2.final.json) (16 intents propios y 4 de Amazon); se importa en **Build → JSON Editor** |
| Endpoint | ARN de `SmartParkAlexaBackend` en `us-east-1` (no se versiona) |
| Verificación | Disparador Alexa Skills Kit con Skill ID y comprobación de `ALEXA_SKILL_ID` en el código ([`lambda_function.py`](../lambda/lambda_function.py#L38-L41)) |
| Prueba | **Test → Development** en el simulador |

La configuración no cambió respecto a la P4 ([`alexa-practica-4.md`](alexa-practica-4.md)). <!-- PENDIENTE (Henry, antes de las pruebas; O1/A4): si se despliega la skill con orden_barrera (V2), anotar aquí la versión desplegada y la fecha. -->

### 3.5 Reportes: herramienta, acceso a datos y permisos

| Archivo | Contenido |
|---|---|
| [`export_history.py`](../reports/powerbi/export_history.py) | Exportador de `SmartParkHistory` a CSV |
| [`test_export_history.py`](../reports/powerbi/test_export_history.py) | 8 pruebas unitarias del exportador |
| [`powerquery-transformaciones.pq`](../reports/powerbi/powerquery-transformaciones.pq) | Consultas M: tipos, hora local, `bootId` / `seq`, clave `EventUID` |
| [`dax-modelo-smartpark.dax`](../reports/powerbi/dax-modelo-smartpark.dax), [`medidas-smartpark.tmdl`](../reports/powerbi/medidas-smartpark.tmdl), [`relaciones-smartpark.tmdl`](../reports/powerbi/relaciones-smartpark.tmdl) | Tablas DAX, medidas y relaciones 1:* con filtro de dimensión a hecho |
| [`smartpark-theme.json`](../reports/powerbi/smartpark-theme.json) | Tema visual |
| [`SmartPark_Reportes.pbix`](../reports/powerbi/SmartPark_Reportes.pbix), [`SmartPark_Reportes.pdf`](../reports/powerbi/SmartPark_Reportes.pdf) | Reporte y su exportación |
| [`modelo-y-tablas-powerbi.md`](../reports/powerbi/modelo-y-tablas-powerbi.md), [`diccionario.md`](../reports/powerbi/diccionario.md) | Modelo, páginas y diccionario de campos |

**Exportador** ([`read_dynamodb()`](../reports/powerbi/export_history.py#L73-L98)):
1. **Comprobación del esquema:** `DescribeTable` verifica que la clave sea `thingName` + `eventKey`. Si no coincide, se detiene en lugar de leer con `Scan`.
2. **Lectura:** `Query` con `thingName = :thing AND eventKey BETWEEN :start AND :end`, paginado con `LastEvaluatedKey` ([`read_pages()`](../reports/powerbi/export_history.py#L100-L108)).
3. **Limpieza:** normaliza los tipos, quita los duplicados por `(thingName, eventId)` y reemplaza los cuatro CSV solo cuando terminó de leer todo ([`write_export()`](../reports/powerbi/export_history.py#L243)).
4. **Credenciales:** usa un perfil local de AWS (`--profile`), nunca claves en el código ([L274](../reports/powerbi/export_history.py#L274)).
5. **Salida:** los CSV quedan en `reports/powerbi/data/`, que está en `.gitignore`. La evidencia de cada sesión se copia a `docs/evidencias/` (4.1).

**Permisos.** El perfil necesita solo `dynamodb:DescribeTable` y `dynamodb:Query` sobre `SmartParkHistory`. `Scan` queda fuera, salvo que alguien pase `--allow-scan` y agregue ese permiso. Power BI lee los CSV locales: no tiene credenciales de AWS ni puede escribir en las tablas o en el Shadow. PF-08 comprueba que el perfil no puede escribir.

**Dependencia en Windows.** `export_history.py` usa `zoneinfo` para la hora de Bolivia ([L13](../reports/powerbi/export_history.py#L13), [L272](../reports/powerbi/export_history.py#L272)). Windows no trae la base de zonas IANA y [`requirements.txt`](../reports/powerbi/requirements.txt) solo instala `boto3`, así que en Windows hace falta `pip install tzdata`, como indica el [README de Power BI](../reports/powerbi/README.md). Sin ese paquete, las pruebas del exportador fallan al importar (4.5) y el exportador termina con error al validar la zona.

**Frecuencia de actualización.** Una exportación diaria, y una más antes de cada revisión o demo (RNF14). <!-- PENDIENTE (Isabella, antes de las pruebas): confirmar la frecuencia real y la licencia de Power BI usada. -->

## 4. Pruebas y Validaciones

### 4.1 Plan de pruebas

Se conservan seis pruebas de la P4 que cumplieron y prueban componentes que no cambiaron, y se agregan ocho para lo nuevo del Proyecto Final. Los resultados heredados salen del [informe entregado de la P4](https://github.com/ciriarte-dev/smartpark-iot-practice-4-aws-alexa/blob/49b544f/docs/informe-practica-4.md) (sesión del 22-Nov-2026); su evidencia está en [`evidencias/pruebas/`](evidencias/pruebas/). Las heredadas se renumeran: la columna "ID P4" da la equivalencia.

| ID | Origen | ID P4 | Prueba | Requisitos | Rep. | Hoja de registro |
|---|---|---|---|---|---|---|
| PF-01 | Heredada de la P4 (22-Nov-2026) | PF-01 | Lectura del HC-SR04 y de una plaza; cambio en `reported` | RF1, RF2 | 30 lecturas | — |
| PF-02 | Heredada de la P4 (22-Nov-2026) | PF-02 | Barrera y consultas por voz | RF3–RF6 | 6 órdenes, 48 lecturas | — |
| PF-03 | Heredada de la P4 (22-Nov-2026) | PF-04 | Almacenamiento del histórico | RF10, RF12 | 86 ítems | — |
| PF-04 | Heredada de la P4 (22-Nov-2026) | PF-07 | Plazas, modo y antirrebote por voz | RF14, RF3 | 14 videos | — |
| PNF-01 | Heredada de la P4 (22-Nov-2026) | PNF-02 | Exactitud del HC-SR04 | RNF2 | 45 lecturas | — |
| PNF-02 | Heredada de la P4 (22-Nov-2026) | PNF-04 | IR → LED por cuadros | RNF9 (E1) | 4 ocupaciones | — |
| PF-05 | Nueva | — | Portal cautivo | RF16 | 4 casos | [PF-05](evidencias/hojas-registro/pf-05-portal.md) |
| PF-06 | Nueva | — | Apertura y cierre automáticos | RF13 (E2, E5, E6) | 3 ciclos + lleno | [PF-06](evidencias/hojas-registro/pf-06-apertura-cierre-automaticos.md) |
| PF-07 | Nueva | — | Cierre bloqueado por E3 | RF13 (E3) | 3 + 3 | [PF-07](evidencias/hojas-registro/pf-07-cierre-bloqueado-e3.md) |
| PF-08 | Nueva | — | Reportes | RF17, RF18 | 1 | [PF-08](evidencias/hojas-registro/pf-08-reportes.md) |
| PNF-03 | Nueva | — | Tiempo de configuración de red | RNF13 | 10 | [PNF-03](evidencias/hojas-registro/pnf-03-tiempo-configuracion-red.md) |
| PNF-04 | Nueva | — | Respuesta de la lógica automática | RNF9 (E5, E6) | 10 + 10 | [PNF-04](evidencias/hojas-registro/pnf-04-respuesta-logica-automatica.md) |
| PNF-05 | Nueva | — | Estabilidad e integridad del periodo | RNF1, RNF7 | ≥ 30 min | [PNF-05](evidencias/hojas-registro/pnf-05-estabilidad-integridad.md) |
| PNF-06 | Nueva | — | Actualidad de los reportes | RNF14 | 10 | [PNF-06](evidencias/hojas-registro/pnf-06-actualidad-reportes.md) |
| PA-01 a PA-03 | Automáticas | — | Compilación, firmware con dobles, Lambdas y exportador (4.5) | Regresión, RNF3, RNF5, RNF10, RNF12 | 1 | — |

Orden de ejecución y preparación: [checklist](evidencias/hojas-registro/checklist-sesion-pruebas.md).

**Condiciones (§2.2 del enunciado).**
- Cada tiempo se mide ≥ 10 veces y se informa con media y máximo, en décimas de segundo: video ≥ 30 fps (`pts_time` de cada cuadro) o log serie con la hora del PC (`pio device monitor -f time`) y las trazas `SERVO inicio` / `SERVO fin_estimado` con `t_ms`.
- Todo se mide sobre el objeto físico.
- La integridad del almacenamiento se comprueba por identificador: cada `eventId` (`bootId-seq`) publicado debe estar en `SmartParkHistory`.
- La evidencia de cada prueba nueva se guarda en `docs/evidencias/proyecto-final/<ID>/`.
- Un requisito sin prueba en vivo se declara ⬜ No verificado o 🔬 Verificado con prueba automática en 5.1.

**Aviso: reiniciar el ESP32 antes de PNF-05.** La conexión con AWS se corta a los 60 min conectados acumulados (1.1); los 30 min de PNF-05 deben empezar con el contador en cero.

**Por qué se heredan esas seis pruebas.** Cumplieron en la P4 y el código que prueban no cambió. Se comparó `main` (`b01dd`, 9-Dic) con la P4 (`49b544f`, importada aquí en `cfdb73e`): las Lambdas, el modelo de Alexa y `HistoryPublisher` son idénticos; `UltrasonicSensor.cpp` y `ParkingDisplay.cpp` solo cambian un comentario del `#include`; `Parking.cpp` agrega `hasConfirmedFreeSlot()` sin tocar `update()`. Los cambios de la sección 6 (O1, O6, A1) agregan un formato de orden, un tipo de evento y una traza; no modifican la medición, el conteo ni la validación que prueban estas seis.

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
| PF-05 | Nueva | RF16 | `WIFI_RESET CONFIRM` → `SmartPark-Config` desde el celular → elegir la red y guardar; repetir con una clave incorrecta; reiniciar el ESP32; reabrir con `WIFI_CONFIG` | 1 por caso (4 casos) | Solo se guarda la red válida; con clave incorrecta el portal sigue abierto y se conserva el perfil anterior; tras reiniciar se reconecta solo; la reapertura funciona sin reprogramar | | | |
| PF-06 | Nueva | RF13 (E2, E5, E6) | En `automatico` con plazas libres: objeto a < 15 cm del HC-SR04 → abre; retirarlo → cierra. Con las 4 plazas ocupadas, el objeto no abre (LCD `APERTURA BLOQ.`) | 3 ciclos + 1 caso lleno | Abre solo con plaza libre confirmada; cierra al quedar libre la entrada; movimientos en el histórico con `origin = edge` | | | |
| PF-07 | Nueva | RF13 (E3) | Barrera abierta: *"cierra la barrera"* con un objeto en la entrada; repetir sin objeto | 3 + 3 | Con la entrada ocupada no cierra y `ultima_orden.resultado = bloqueada`; con la entrada libre cierra | | | |
| PF-08 | Nueva | RF17, RF18 | `export_history.py` con el perfil de solo lectura → **Actualizar** en Power BI → filtrar por *Thing* y por fechas; buscar los eventos de PF-05 a PF-07; intentar escribir con el perfil | 1 | Aparecen los datos nuevos; los filtros funcionan; el perfil no puede escribir | | | |

<!-- PENDIENTE: resultados de PF-05 a PF-08. -->

**PF-01.** Las 30 lecturas tienen un error máximo de 0,5 cm y la detección es correcta en 30/30 (`true` a 10 cm, `false` a 20 y 30 cm). La captura del Shadow muestra `distancia_cm`, `vehiculo_detectado` y `barrera` en `reported`; la hoja anota el cambio de la plaza 1 en `update/accepted` a las 19:24:41. *Código:* `UltrasonicSensor` y `Parking::update()` sin cambios desde la P4.

<img src="evidencias/pruebas/PF-01/pf01-10cm.jpeg" alt="Objeto a 10 cm del HC-SR04" width="300"> <img src="evidencias/pruebas/PF-01/pf01-10cmResultado.jpeg" alt="Lectura de 9,9 cm en el monitor serie" width="300">

*PF-01: objeto a 10 cm y lectura de 9,9 cm con `Vehiculo detectado: SI`.*

**PF-02.** Las 3 aperturas y los 3 cierres por voz dejaron `desired.barrera` en el valor pedido (6/6). En la detección coinciden 46 de 48 lecturas: las 2 discrepancias son "No" a 17 cm, dentro de la histéresis de 15–18 cm, donde el firmware conserva el estado anterior; a 10 y 18 cm coinciden 24/24. *Código:* consultas (`sensor_handlers.py`, `get_reported_fields`) y regla de apertura (E2) sin cambios. **Alcance:** el resultado vale para la apertura y las consultas. El cierre por voz ahora depende de E3 y se prueba en PF-07, que también ejercita el formato V2 de las órdenes (O1).

**PF-03.** Las exportaciones tienen 38 `barrier_changed` (31 `legado`, 7 `edge`), 40 `occupancy_changed` y 8 `sample`; deduplicadas por `eventKey`, quedan 86 ítems únicos, todos con `thingName`, `eventKey`, `eventId`, `occurredAt`, `receivedAt`, `eventType`, `origin`, `schemaVersion` y `data`. La voz figura como `legado` porque en la P4 la skill escribía V1; el origen `voz` se comprueba en PF-08. RF11 (validación y descarte) queda con PA-03. *Código:* `HistoryPublisher` y `SmartParkHistoryProcessor` sin cambios.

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
| `AMAZON.HelpIntent`, `CancelIntent`, `StopIntent` | PF-04 | *"ayuda"*, *"cancela"*, *"detener"* | *"Dentro de SmartPark puedes decir abrir, cerrar…"* (#281 / 9,373), *"Hasta luego."* (#161 / 5,400) | [`Ayuda.mp4`](evidencias/pruebas/PF-07/Ayuda.mp4), [`Cancelar.mp4`](evidencias/pruebas/PF-07/Cancelar.mp4), [`Detener.mp4`](evidencias/pruebas/PF-07/Detener.mp4) |

Los intents de vinculación (`VincularParqueoIntent`, `CambiarVinculacionIntent`, `DesvincularParqueoIntent`) y de cambio de modo (`ActivarModoAutomaticoIntent`, `ActivarModoManualIntent`) se verifican con PA-03. `AMAZON.NavigateHomeIntent` no tiene frases propias.

### 4.3 Pruebas no funcionales

| ID | Origen | RNF | Procedimiento | Rep. | Media | Máximo | Criterio | Evidencia | Estado |
|---|---|---|---|---|---|---|---|---|---|
| PNF-01 | Heredada de la P4 (22-Nov-2026) | RNF2 | 10 series de `DISTANCE` a 10, 20 y 30 cm (`pf01.xlsx`) + 5 lecturas por distancia (hoja de la sesión) | 45 | Error 0,24 cm | Error 1,0 cm (20 cm) | ≤ 1 cm | [`pf01.md`](evidencias/pruebas/PF-01/pf01.md), [`registro-no-funcionales.md`](evidencias/pruebas/PNF-01/registro-no-funcionales.md) | ✅ Cumple |
| PNF-02 | Heredada de la P4 (22-Nov-2026) | RNF9 (E1) | Cubrir un IR y medir hasta el cambio del LED, cuadro a cuadro en `pf01-sesion.mp4` | 4 ocupaciones (+1 liberación) | 0,133 s | 0,167 s (± 0,033 s) | ≤ 0,3 s | [`mediciones.csv`](evidencias/pruebas/PNF-04/mediciones.csv), [`cuadros/`](evidencias/pruebas/PNF-04/cuadros/) | ✅ Cumple |
| PNF-03 | Nueva | RNF13 | Desde "Guardar" en el portal hasta `AWS MQTT/TLS conectado` | 10 | | | máx ≤ 60 s | | |
| PNF-04 | Nueva | RNF9 (E5, E6) | Objeto frente al sensor → barrera abierta; objeto retirado → fin del cierre | 10 + 10 | | | Apertura ≤ 2,7 s; cierre ≤ 1,2 s | | |
| PNF-05 | Nueva | RNF1, RNF7 | ESP32 recién reiniciado; 30 min de uso normal (incluye PF-06, PF-07 y PNF-04); exportar `SmartParkHistory` y cruzar por `eventId` | 1 sesión ≥ 30 min | — | — | 0 reinicios, 0 bloqueos; integridad ≥ 99 % | | |
| PNF-06 | Nueva | RNF14 | Desde el `receivedAt` del último evento hasta que se ve en Power BI tras exportar y **Actualizar** | 10 | | | máx ≤ 5 min | | |

<!-- PENDIENTE: resultados de PNF-03 a PNF-06. -->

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

### 4.4 Análisis de fallas, correcciones y nueva medición

Cada falla sigue el ciclo diagnóstico → corrección → **nueva medición** (O12). Las fichas F1–F13 de la P4 ([§4.4 del informe entregado](https://github.com/ciriarte-dev/smartpark-iot-practice-4-aws-alexa/blob/49b544f/docs/informe-practica-4.md#44-análisis-de-fallas-y-correcciones)) son el antecedente; esta guía sale de ellas y del código:

| Síntoma | Qué revisar | Causa probable |
|---|---|---|
| Reinicio (reaparece `=== SmartPark V2 - ESP32 ===`, [`main.cpp`](../src/main.cpp#L137)) | Tensión del pin 3V3 al mover el servo; causa de reinicio (O5) | Caída de tensión por el SG90 (F1 de la P4, O3) |
| Reconexión de más de 60 s | `AWS: intento fallido n/10; siguiente en … ms` ([L239](../src/AwsIoTManager.cpp#L239)) | Espera acumulada del *backoff* (O2) |
| Hueco de `seq` en DynamoDB | `Historico: … cola_llena=…` de `STATUS` ([L135](../src/AwsIoTManager.cpp#L135)); `history_invalid` en CloudWatch ([L119](../lambda/history_lambda_function.py#L119)) | Cola de plazas llena en una ráfaga (F6 de la P4) o evento inválido |
| El portal no aparece | `WiFi: portal no disponible` ([L76](../src/WifiProvisioning.cpp#L76)) | Clave del AP fuera de 8–63 caracteres o NVS no disponible |
| El reporte no muestra datos nuevos | `resumen.json` y hora de la exportación | Exportación no ejecutada; falta `tzdata` en Windows (3.5) |

Fichas de la sesión:

| Ficha | Prueba | Síntoma | Datos de diagnóstico | Causa | Corrección (commit) | Nueva medición | Estado |
|---|---|---|---|---|---|---|---|
| F1 | | | | | | | |

<!-- PENDIENTE (Isabella + Carlos, con los datos de mañana): llenar con los datos de la sesión de pruebas del 9-Dic. -->

### 4.5 Pruebas automáticas

| ID | Alcance | Comando | Commit | Resultado | Salida |
|---|---|---|---|---|---|
| PA-01 | Compilación del firmware | `pio run` (después de `pio run -t clean`) | `1cdce` | SUCCESS · RAM 15,6 % (51 272 / 327 680 B) · Flash 77,3 % (1 013 401 / 1 310 720 B) | [`pio-run.txt`](evidencias/proyecto-final/pruebas-automaticas/pio-run.txt) |
| PA-02 | Firmware con dobles (incluye portal y barrera automática) + contrato del histórico | `SMARTPARK_HISTORY_PYTHON=… sh test/run_host_tests.sh` | `1cdce` | 9/9 suites PASS (8 del firmware + contrato: 14 cargas MQTT del firmware aceptadas por la Lambda) | [`host-tests.txt`](evidencias/proyecto-final/pruebas-automaticas/host-tests.txt) |
| PA-03 | Lambdas y exportador de reportes | `python -m unittest discover -s tests -v` (en `lambda/`, con `AWS_EC2_METADATA_DISABLED=true` y `PYTHONUTF8=1`); `python -m unittest discover -s reports/powerbi -v` | `1cdce` | Lambdas 108/108 OK · exportador 8/8 OK con `tzdata` instalado | [`lambda-unittest.txt`](evidencias/proyecto-final/pruebas-automaticas/lambda-unittest.txt), [`powerbi-unittest.txt`](evidencias/proyecto-final/pruebas-automaticas/powerbi-unittest.txt) |

Ejecutadas el 2026-12-08 sobre el commit `1cdce`, sin cambios locales en `src/`, `include/`, `lib/`, `test/`, `lambda/` ni `reports/powerbi/`, en Windows 11 (PlatformIO Core 6.2.0, g++ 16.2.0 de MSYS2, Python 3.13.0). `pio run` usó `include/config.h` e `include/secrets.h` locales copiados de las plantillas, sin versionar. Cada salida tiene una cabecera con fecha, commit, comando y versión de la herramienta.

Frente a la P4 (PA-02 6/6, PA-03 108/108): las Lambdas siguen en 108/108; PA-02 pasa de 6 a 9 suites, con las nuevas de la barrera automática (E5, E6) y del portal (RF16), y el contrato pasa de 12 a 14 cargas; el exportador de reportes (8 pruebas) es nuevo.

**Fallo de entorno en el exportador.** La primera ejecución de `reports/powerbi` falló al importar `test_export_history` (`ZoneInfoNotFoundError: 'No time zone found with key America/La_Paz'`): Windows no trae la base de zonas IANA y [`requirements.txt`](../reports/powerbi/requirements.txt) solo instala `boto3`. Con `tzdata` en el entorno, como indica [`reports/powerbi/README.md`](../reports/powerbi/README.md), pasaron las 8 pruebas sin cambiar código. Las dos ejecuciones están en [`powerbi-unittest.txt`](evidencias/proyecto-final/pruebas-automaticas/powerbi-unittest.txt). Las salidas de la P4 (commit `b6f1c5e`) quedan como antecedente en [`evidencias/pruebas-automaticas/`](evidencias/pruebas-automaticas/).

<!-- PENDIENTE (Carlos, en la entrega): si el código cambia antes de la entrega, volver a ejecutar PA-01 a PA-03 sobre el commit final y actualizar esta tabla. -->

## 5. Resultados

### 5.1 Matriz de cumplimiento

| Req. | Prueba | Estado | Evidencia |
|---|---|---|---|
| RF1, RF2 | PF-01 | ✅ Cumple (heredada de la P4) | 4.2 |
| RF3–RF6 | PF-02, PF-04 | ✅ Cumple (heredada de la P4) para la apertura y las consultas; el cierre con E3, en RF13 | 4.2 |
| RF7–RF9 | PA-03 | 🔬 Verificado con prueba automática (PIN de 300 s y 3 intentos, cambio, desvinculación, Thing inexistente) | [`lambda-unittest.txt`](evidencias/proyecto-final/pruebas-automaticas/lambda-unittest.txt) |
| RF10 | PF-03 | ✅ Cumple (heredada de la P4) | 4.2 |
| RF11 | PA-03 | 🔬 Verificado con prueba automática (inválidos y duplicados) | [`lambda-unittest.txt`](evidencias/proyecto-final/pruebas-automaticas/lambda-unittest.txt) |
| RF12 | PF-03, PF-06, PF-08 | | |
| RF13: E1 | PNF-02 | ✅ Cumple (heredada de la P4) | 4.3 |
| RF13: E2, E5, E6 | PF-06 | | |
| RF13: E3 | PF-07 | | |
| RF13: E4 | PA-02 | 🔬 Verificado con prueba automática | [`host-tests.txt`](evidencias/proyecto-final/pruebas-automaticas/host-tests.txt) |
| RF14 | PF-04 | ✅ Cumple (heredada de la P4) | 4.2 |
| RF16 | PF-05 | | |
| RF17, RF18 | PF-08 | | |
| RF19 | Sección 6 | ✅ 16 atendidas · 2 justificadas | Sección 6 |
| RNF1 | PNF-05 | | |
| RNF2 | PNF-01 | ✅ Cumple (heredada de la P4) | 4.3 |
| RNF3 | PA-02 | 🔬 Verificado con prueba automática (antirrebote y conteos con dobles) | [`host-tests.txt`](evidencias/proyecto-final/pruebas-automaticas/host-tests.txt) |
| RNF4 | — | ⬜ No verificado (en la P4, ❌ con cronómetro: máx 4 s) | — |
| RNF5 | PA-02 | 🔬 Verificado con prueba automática (periodo, cuota y reserva) | [`host-tests.txt`](evidencias/proyecto-final/pruebas-automaticas/host-tests.txt) |
| RNF6 | — | ⬜ No verificado (PA-02 cubre el *backoff* y el GET al reconectar, no el tiempo) | — |
| RNF7 | PNF-05 | | |
| RNF8 | — | ⬜ No verificado | — |
| RNF9: IR → LED | PNF-02 | ✅ Cumple (heredada de la P4) | 4.3 |
| RNF9: E5, E6 | PNF-04 | | |
| RNF10 | PA-02 | 🔬 Verificado con prueba automática (cola, reconexión y desborde del histórico) | [`host-tests.txt`](evidencias/proyecto-final/pruebas-automaticas/host-tests.txt) |
| RNF11 | Cálculo | ✅ Cumple (cálculo) | 5.7 |
| RNF12 | PA-03, revisión | 🔬 Verificado con prueba automática y revisión del repositorio | 3.3 |
| RNF13 | PNF-03, PF-05 | | |
| RNF14 | PNF-06 | | |

<!-- PENDIENTE: estados de RF12, RF13 (E2, E3, E5, E6), RF16–RF18, RNF1, RNF7, RNF9 (E5, E6), RNF13 y RNF14 con los resultados de las pruebas nuevas. -->

### 5.2 Resultados no funcionales

| RNF | Objetivo | Medido (media / máximo) | Margen | Estado |
|---|---|---|---|---|
| RNF1 | ≥ 30 min; 0 reinicios, 0 bloqueos | | | |
| RNF2 | ≤ 1 cm | 0,24 / 1,0 cm (P4) | 0 cm | ✅ |
| RNF7 | ≥ 99 % | | | |
| RNF9 IR → LED | ≤ 0,3 s | 0,133 / 0,167 s (P4) | 0,133 s | ✅ |
| RNF9 E5 / E6 | ≤ 2,7 / 1,2 s | | | |
| RNF13 | ≤ 60 s | | | |
| RNF14 | ≤ 5 min (demo) | | | |
| RNF11 | < 0,30 USD/mes | ≈ 0,15 USD/mes (5.7) | ≈ 0,15 USD | ✅ |

<!-- PENDIENTE: resultados de PNF-03 a PNF-06. -->

### 5.3 Datos almacenados e integridad por identificador

| `bootId` | Inicio | Fin | `seq` publicados (log serie) | `seq` en DynamoDB | Faltantes | Integridad | Latencia media / máx. |
|---|---|---|---|---|---|---|---|
| | | | | | | | |

**Muestra de datos almacenados.** Antecedente de la P4: [`historial-muestra.csv`](evidencias/pruebas/PF-04/historial-muestra.csv) (50 ítems: 8 `sample`, 40 `occupancy_changed` y 2 `barrier_changed`) y [`historial-barrera.csv`](evidencias/pruebas/PF-04/historial-barrera.csv) (38 `barrier_changed`), exportados de la consola de DynamoDB. <!-- PENDIENTE (Isabella, con los datos de mañana): enlazar la exportación de la sesión en docs/evidencias/proyecto-final/PF-04/ y copiar aquí un ítem por tipo de evento. -->

### 5.4 Indicadores obtenidos en los reportes

| Página | Indicador | Valor con los datos de la sesión | Decisión que permite |
|---|---|---|---|
| 1 | Eventos por día y por origen | | |
| 2 | % de ocupación por plaza y hora pico | | |
| 3 | Aperturas por origen; tiempo abierta | | |
| 4 | Minutos con el parqueo lleno; episodios de lleno | | |
| 5 | Permanencia media y P95 por plaza | | |
| 6 | Integridad por `bootId` / `seq`; latencia | | |

<!-- PENDIENTE (Isabella + Carlos, con los datos de mañana): llenar con los datos de la sesión de pruebas del 9-Dic. -->

### 5.5 Análisis de la decisión Edge / Nube

| Regla | Edge, P4 (informe entregado) | Edge, Proyecto Final | Camino equivalente en la Nube | ¿Funciona sin red? |
|---|---|---|---|---|
| E1 IR → LED | Máx 0,167 s en 4 ocupaciones (PNF-02) | | Shadow → regla → Lambda → `desired` → `delta` | Sí (Edge) / No (Nube) |
| E5 apertura automática | — (regla nueva) | | ídem | Sí / No |
| E6 cierre automático | — (regla nueva) | | ídem | Sí / No |
| E2 / E3 bloqueos | Bloqueo visto en la LCD; sin tiempo medido | | ídem | Sí / No |

**Análisis con los datos de la P4** ([§5.1](https://github.com/ciriarte-dev/smartpark-iot-practice-4-aws-alexa/blob/49b544f/docs/informe-practica-4.md#51-matriz-de-cumplimiento) y [§5.4](https://github.com/ciriarte-dev/smartpark-iot-practice-4-aws-alexa/blob/49b544f/docs/informe-practica-4.md#54-análisis-de-la-decisión-edge--nube) del informe entregado).
- **Tiempo.** Una decisión en el Edge tardó como máximo 0,167 s. Una orden de voz, que recorre Alexa → Lambda → Shadow → ESP32, tardó 1,9 s de media y hasta 4 s medidos con cronómetro. Una regla en la Nube tendría que recorrer un camino parecido (Shadow → regla → Lambda → `desired` → `delta`), así que cada decisión pasaría de décimas de segundo a segundos. Para E5 eso es un conductor esperando frente a la barrera.
- **Disponibilidad.** En la P4 la reconexión tardó de 1 a 4 min. Con las reglas en la Nube, la barrera quedaría sin control durante cada corte. En el Edge, E1–E6 no dependen de la red (RNF10).
- **Costo de la decisión.** Cambiar una regla del Edge exige reprogramar el ESP32. Por eso el modo y el antirrebote se exponen por el Shadow (RF14), y las reglas que necesitan histórico o varios parqueos se proponen en la Nube (8).

<!-- PENDIENTE (Isabella + Carlos, con los datos de mañana): llenar con los datos de la sesión de pruebas del 9-Dic. -->

### 5.6 Desviaciones

| # | Diseñado | Implementado o medido | Efecto | Tratamiento |
|---|---|---|---|---|
| D1 | Órdenes por voz con origen `voz` (V2) | La skill escribe V1 y queda `legado` | La página 3 no separa la voz de otros clientes V1 | O1 (sección 6) |
| D2 | Aperturas rechazadas en la página 4 | No se publica `order_rejected` | No se cuentan los rechazos | O6 (sección 6) |
| D3 | Reapertura del portal con un pulsador (ejemplo de RF16) | Reapertura por Serial (`WIFI_CONFIG`, `WIFI_RESET CONFIRM`) y apertura automática si falla la red | Cambiar de red mientras la anterior funciona exige el cable USB | 1.2; recomendación en 8 |
| D4 | Exportador instalable solo con `requirements.txt` | En Windows falta `tzdata` | La exportación y sus pruebas fallan hasta instalarlo a mano | 3.5; recomendación en 8 |
| D5 | Operación continua con AWS | La conexión se corta a los 60 min conectados (`AWS_DEMO_MAX_CONNECTED_MS`) | Pasados 60 min el control local sigue, pero sin Shadow ni histórico hasta reiniciar | Límite de la demo (1.1); con `0` el límite se desactiva ([`config.example.h`](../include/config.example.h#L102)) |

<!-- PENDIENTE (Carlos, con los datos de mañana): cerrar D1 y D2 según lo que entregue Henry y agregar las desviaciones de la sesión de pruebas. -->

### 5.7 Costo ampliado

Escenario de la P4: un Thing, 30 días con conexión continua (cota superior), con las frecuencias del código (2.11) y las tarifas de `us-east-1` verificadas el 2026-11-21 ([informe de la P4, §5.6](https://github.com/ciriarte-dev/smartpark-iot-practice-4-aws-alexa/blob/49b544f/docs/informe-practica-4.md#56-costo-mensual-estimado)).

| Componente | Uso mensual | Costo sin capa gratuita (USD) |
|---|---|---|
| IoT Core, Lambda y DynamoDB (cálculo de la P4) | ≈ 77 700 mensajes, ≈ 31 500 operaciones de Shadow, ≈ 18 600 invocaciones, ≈ 17 100 escrituras | ≈ 0,15 (peor caso ≈ 0,23) |
| DynamoDB: `Query` de los reportes | 1 exportación/día de ≈ 570 ítems de ≈ 0,6 KB ≈ 342 KB → ≈ 43 RRU/día (lectura eventual) ≈ 1300 RRU/mes | 0,125 por millón → < 0,001 |
| DynamoDB: `DescribeTable` | 1 por exportación | Sin costo |
| Transferencia de datos de salida | < 15 MB/mes | Dentro de los 100 GB gratuitos → 0 |
| Herramienta de reportes | Power BI Desktop, archivo local sin publicación en Power BI Service | 0 |
| **Total** | | **≈ 0,15 USD/mes** (< 0,30 de RNF11); con la capa gratuita ≈ 0,01 |

Ampliar los reportes no cambia el costo: leer el histórico una vez al día cuesta menos de una milésima de dólar al mes. Publicar en Power BI Service para compartirlo con actualización programada costaría una licencia Pro por usuario; para un solo administrador no se justifica (8). <!-- PENDIENTE (Isabella, antes de las pruebas): confirmar que se usa Power BI Desktop sin licencia de pago. -->

## 6. Atención de observaciones de la Práctica 4 (RF19)

O1–O14 son las observaciones de la revisión de la P4 (nota del informe: 14/16). A1–A4 son acciones que el informe de la P4 prometió en [§5.5](https://github.com/ciriarte-dev/smartpark-iot-practice-4-aws-alexa/blob/49b544f/docs/informe-practica-4.md#55-desviaciones-y-observaciones) y [§7.1](https://github.com/ciriarte-dev/smartpark-iot-practice-4-aws-alexa/blob/49b544f/docs/informe-practica-4.md#71-cambios-técnicos-sobre-la-implementación-actual) y que ninguna observación cubre. Las promesas de [§4.4](https://github.com/ciriarte-dev/smartpark-iot-practice-4-aws-alexa/blob/49b544f/docs/informe-practica-4.md#44-análisis-de-fallas-y-correcciones) quedan dentro de O3 y O12. Estado verificado el 2026-12-08 en el código de `main` (`1cdce`): desde el último commit de Isabella (`a6c51fe`) y de Henry (`dcfb5`), ambos del 7-Dic, no hay cambios de código que atiendan una fila.

| ID | Observación de la P4 | Acción realizada (o justificación) | Evidencia | Responsable | Estado |
|---|---|---|---|---|---|
| O1 | RF12: la voz se registra como `legado`, porque la skill escribe `desired.barrera` (V1). | Sin cambios: `set_barrier` sigue escribiendo `desired.barrera`. El firmware ya acepta V2 ([`applyDesired()`](../src/AwsIoTManager.cpp#L327-L355)). <!-- PENDIENTE (Henry, antes de las pruebas): set_barrier debe escribir desired.orden_barrera con id, objetivo, origen "voz", solicitada_ms y vence_s; desplegar la Lambda de la skill; registrar un barrier_changed con origin "voz" en DynamoDB. --> | [`set_barrier`](../lambda/services/shadow_service.py#L79-L82) | Henry | ⬜ |
| O2 | El *backoff* duplica la espera hasta 300 s; tras un corte > ≈ 20 min se agotan los 10 intentos y no reconecta sin reiniciar. | Sin cambios: `AWS_RETRY_MAX_MS` sigue en 300 000 ms. Los intentos solo se reinician si cambia el estado de la red ([`networkStep()`](../src/AwsIoTManager.cpp#L201-L207)). <!-- PENDIENTE (Henry, antes de las pruebas): limitar la espera (p. ej. 30 s) y reiniciar el contador al reasociar; evidencia: commit y log serie de un corte largo con reconexión. --> | [`config.example.h`](../include/config.example.h#L104), [`failedAttempt()`](../src/AwsIoTManager.cpp#L232-L242) | Henry | ⬜ |
| O3 | Servo SG90 alimentado desde 3V3: *brownout* probable (F1). | No se puede comprobar en el repositorio. <!-- PENDIENTE (Henry y grupo, antes de las pruebas): confirmar fuente de 5 V propia, masa común y capacitor junto al servo; evidencia: foto del montaje en docs/evidencias/montaje/, circuito en docs/diagrams/proyecto-final/03-circuito y medición de tensión durante el movimiento. --> | — | Grupo (montaje) | ⬜ |
| O4 | Permisos amplios en la consola: `iot:*` sobre `*`, `AWSIoTFullAccess`, `AmazonDynamoDBFullAccess`. | Las plantillas versionadas ya son de mínimo privilegio, sin `iot:*` ni políticas administradas ([`aws-iot-policy.example.json`](aws-iot-policy.example.json), [`processor-execution-policy.example.json`](../aws/history/processor-execution-policy.example.json), [`alexa-execution-policy.example.json`](../lambda/iam/alexa-execution-policy.example.json)). Falta comprobar que sean las que están aplicadas. <!-- PENDIENTE (Henry, antes de las pruebas): exportar las políticas aplicadas en la consola (sin ID de cuenta) y quitar las administradas; agregar la plantilla de solo lectura del acceso a datos de los reportes (dynamodb:DescribeTable y dynamodb:Query sobre SmartParkHistory). --> | Plantillas enlazadas | Henry | ⬜ |
| O5 | El firmware no imprime `esp_reset_reason()` ni el heap. | Sin cambios: no aparecen en `src/` ni en `include/`. <!-- PENDIENTE (Henry, antes de las pruebas): imprimir la causa de reinicio en setup() y ESP.getFreeHeap() / ESP.getMinFreeHeap() en STATUS; evidencia: commit y log serie de PNF-01. --> | [`setup()`](../src/main.cpp#L128-L141), [`printStatus()`](../src/AwsIoTManager.cpp#L115-L139) | Henry | ⬜ |
| O6 | Las aperturas rechazadas por E2 no llegan al histórico. | Sin cambios: no existe `order_rejected` en el firmware ni en `validate_event()`. <!-- PENDIENTE (Henry, antes de las pruebas): publicar order_rejected (bloqueada o vencida) y aceptarlo en validate_event(); evidencia: commit, prueba en lambda/tests/ e ítem en DynamoDB. --> | [`validate_event()`](../lambda/history_lambda_function.py#L87-L108) | Henry | ⬜ |
| O7 | Una sola sesión de pruebas, sin log serie ni exportación de CloudWatch. | Evidencia esperada: al menos dos sesiones, con el log serie completo de cada una y la exportación de CloudWatch de `SmartParkHistoryProcessor` y de la Lambda de la skill en `docs/evidencias/`. <!-- PENDIENTE (Isabella, con los datos de mañana): sesión de pruebas. --> | — | Isabella | ⬜ |
| O8 | Estabilidad medida 10 min (no 15). | Evidencia esperada: log serie de ≥ 30 min continuos con el sistema completo (RNF1), con `STATUS` al inicio y al final y los eventos del periodo en DynamoDB y en Power BI. <!-- PENDIENTE (Isabella, con los datos de mañana): PNF-01. --> | — | Isabella | ⬜ |
| O9 | Respuesta por voz cronometrada en segundos enteros; cortes de red en minutos. | Evidencia esperada: video ≥ 30 fps con el simulador y el servo en el mismo cuadro, tiempos en décimas, ≥ 10 repeticiones con media y máximo (RNF4); cortes medidos con el log serie (RNF6). <!-- PENDIENTE (Isabella, con los datos de mañana): PF-02 y PF-06. --> | — | Isabella | ⬜ |
| O10 | 7 de 40 transiciones IR; latencia de almacenamiento (Δ1) sin medir. | Evidencia esperada: 40 transiciones IR cruzadas por `eventId` con la exportación de DynamoDB (RNF3), y la latencia de almacenamiento a partir de los atributos de los ítems y de CloudWatch (RNF8). <!-- PENDIENTE (Isabella, con los datos de mañana): PF-03 y PF-04. --> | — | Isabella | ⬜ |
| O11 | RNF10, E2, E3, E4 y PF-03 solo con pruebas automáticas. | Evidencia esperada: prueba en vivo con el objeto físico de E1–E6 sin red, de E4 con una orden vencida y de la vinculación (PF-03), con video y log serie. <!-- PENDIENTE (Isabella, con los datos de mañana): PF-01, PF-03 y PF-06. --> | — | Isabella | ⬜ |
| O12 | Ninguna falla se volvió a medir tras identificar su causa. | Evidencia esperada: cada ficha de 4.4 con diagnóstico, corrección (commit) y nueva medición. <!-- PENDIENTE (Isabella + Carlos, con los datos de mañana): depende de los resultados de la sesión de pruebas. --> | [4.4](#44-análisis-de-fallas-correcciones-y-nueva-medición) | Equipo | ⬜ |
| O13 | Endpoint real de AWS IoT en la plantilla de configuración. | Sin cambios: la plantilla todavía tiene el endpoint real. <!-- PENDIENTE (Henry, antes de las pruebas): reemplazarlo por xxxxxxxxxxxxxx-ats.iot.us-east-1.amazonaws.com; evidencia: commit. El endpoint sigue en el historial de git; no es una credencial (el acceso exige el certificado X.509). --> | [`config.example.h`](../include/config.example.h#L16) | Henry | ⬜ |
| O14 | Trabajo desigual y commits en ráfaga. | Cada integrante hace commits con su propia cuenta y en pasos pequeños durante el proyecto. <!-- PENDIENTE (Carlos, en la entrega): resumen de commits por autor y por fecha con git shortlog -sn y git log --format="%an %ad". --> | Historial de commits del repositorio | Equipo | ⬜ |
| A1 | §5.5 #5 y §7.1: el firmware no registra la hora ni el `eventId` de cada publicación del histórico. | Imprimir en el log serie `epoch_ms` y `eventId` de cada publicación. Habilita RNF7 (cruce uno a uno con DynamoDB) y RNF8 (latencia desde la publicación). <!-- PENDIENTE (Henry, antes de las pruebas; prioridad alta): cargado en el ESP32 antes de la sesión de pruebas de Isabella (miércoles 9-Dic); evidencia: commit y log serie con los eventId publicados. --> | [`HistoryPublisher::publish()`](../src/HistoryPublisher.cpp#L135-L158) | Henry | ⬜ |
| A2 | §7.1: TTL (`expiresAt`, 13 meses) en `SmartParkHistory`. | No se aplicó. Con un solo Thing, unos pocos miles de ítems y almacenamiento dentro de la capa gratuita (25 GB), la retención no influye en ningún RF ni en el costo (RNF11). Queda como recomendación para un uso real (8). | [`table.example.json`](../aws/history/table.example.json) | — | No atendida — justificada |
| A3 | §7.1: GSI `eventType` + `eventKey` para paneles de varios Things. | No se aplicó. Todos los reportes consultan un Thing con `Query` sobre la clave primaria `thingName` + `eventKey` (RF18). El índice solo sirve para paneles de varios parqueos, que este caso no tiene (1.2). | [`table.example.json`](../aws/history/table.example.json), [`export_history.py`](../reports/powerbi/export_history.py#L74-L90) | — | No atendida — justificada |
| A4 | §7.1: la respuesta de voz no explica un bloqueo (`reported.ultima_orden`). | Ligada a O1: mismo cambio y mismo despliegue de la Lambda de la skill. Con la E3 modificada, un cierre por voz se bloquea si hay algo en la entrada, y hoy Alexa no lo explica. <!-- PENDIENTE (Henry, antes de las pruebas): leer reported.ultima_orden tras la orden y explicar "bloqueada" o "vencida". Si O1 no se hace, en la entrega pasa a "No atendida — justificada" y en la demo se explica de palabra el bloqueo de E3. --> | [`barrier_handlers.py`](../lambda/handlers/barrier_handlers.py) | Henry | ⬜ |

**Resumen:** 0 atendidas · 2 no atendidas y justificadas · 16 pendientes.

## 7. Conclusiones

| # | Conclusión | Evidencia |
|---|---|---|
| C1 | Las seis reglas de control corren en el Edge y no dependen de la red. Con los tiempos de la P4, una decisión local tarda décimas de segundo y un viaje por AWS, segundos (5.5). | Diseño en 2.6; PA-02 9/9 suites, incluidas las de E5, E6 y el portal ([`host-tests.txt`](evidencias/proyecto-final/pruebas-automaticas/host-tests.txt)) 🔬 |
| C2 | El portal cambia la red sin recompilar y nunca guarda una red que no se conectó, así que un error de tipeo no deja al objeto sin red. | [`saveConnectedProfile()`](../src/WifiProvisioning.cpp#L99-L113); suite RF16 de PA-02 🔬 |
| C3 | Los reportes no pueden modificar el sistema: leen con un único patrón (P2) y un perfil de solo lectura, y Power BI no guarda credenciales. Si falla el acceso a mitad de la lectura, se conservan los CSV anteriores. | 3.5; PA-03 del exportador 8/8, incluidas `test_scan_requires_opt_in_and_keeps_filters` y `test_access_denied_mid_query_keeps_previous_exports` ([`powerbi-unittest.txt`](evidencias/proyecto-final/pruebas-automaticas/powerbi-unittest.txt)) 🔬 |
| C4 | Agregar los reportes no cambia el costo: leer el histórico una vez al día cuesta menos de 0,001 USD al mes y el total sigue en ≈ 0,15 USD/mes. | 5.7 (cálculo) |
| C5 | Las fallas de medición de la P4 (cronómetro en segundos enteros, 7 de 40 transiciones IR, integridad por conteo) se convirtieron en condiciones del plan: ≥ 10 repeticiones en décimas, 40 transiciones e integridad por `eventId`. | 4.1, sección 6 (O8–O11) |

<!-- PENDIENTE (Carlos, con los datos de mañana): agregar las conclusiones de los resultados medidos (4.2–4.3, 5.1–5.4) y pasar C1–C3 de 🔬 a ✅ si la sesión las confirma. -->

## 8. Recomendaciones

Las observaciones pendientes de la sección 6 no se repiten aquí.

**Montaje.**
- Alimentar el SG90 con una fuente de 5 V propia, con masa común y un capacitor junto al servo. Agregar un divisor de voltaje en el ECHO del HC-SR04 y un traductor de nivel en la I²C de la LCD ([informe de la P4, §7.5](https://github.com/ciriarte-dev/smartpark-iot-practice-4-aws-alexa/blob/49b544f/docs/informe-practica-4.md#75-montaje-eléctrico-para-una-versión-real)).
- Agregar un pulsador de reapertura del portal accesible en la carcasa, para cambiar de red sin USB.
- Usar una barrera con final de carrera: hoy la posición es una estimación por tiempo. Agregar un sensor de seguridad bajo el brazo, porque el HC-SR04 solo ve la zona de entrada.

**Firmware.**
- Guardar la cola del histórico en flash y publicar con QoS 1, para no perder eventos en un reinicio.
- Mostrar en la LCD que el portal está activo, para que el encargado sepa a qué red conectarse sin abrir el monitor serie.

**Nube.**
- Agregar reglas que el Edge no puede cumplir: avisar si el Thing deja de reportar (Lambda programada cada 5 min con `Query` P3 y SNS) y alertar si la ocupación supera el 90 % durante una hora.
- Con varios parqueos, agregar el GSI `eventType` + `eventKey` y el TTL de 13 meses (A2 y A3 de la sección 6).
- Configurar AWS Budgets con una alerta de 1 USD/mes.

**Seguridad.**
- Activar el cifrado de flash y de NVS del ESP32: hoy el perfil WiFi (NVS) y los certificados (compilados en el firmware) quedan en la flash sin cifrar, y quien tenga el objeto puede leerlos.
- Con varios parqueos, registrar cada objeto con *fleet provisioning* de AWS IoT, para no copiar certificados a mano, y revocar el certificado de un objeto perdido.

**Monitoreo.**
- Crear alarmas de CloudWatch sobre `Errors` de `SmartParkHistoryProcessor` y un filtro de métricas sobre `history_invalid`: hoy un evento descartado solo se ve leyendo los logs.

**Reportes.**
- Agregar `tzdata` a `reports/powerbi/requirements.txt` para que el exportador funcione en Windows sin pasos manuales (D4).
- Programar la exportación diaria (Programador de tareas de Windows o una Lambda programada) en lugar de ejecutarla a mano.
- Para varios usuarios: exportar el histórico a S3 con una Lambda programada y publicar el reporte en Power BI Service con actualización automática. La credencial de lectura quedaría en el *gateway* y no en cada equipo.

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

- Enunciado del Proyecto Final: [`Proyecto_final.md`](../Proyecto_final.md). Informe de la Práctica 4: [`informe-practica-4.md`](informe-practica-4.md).
- Informe entregado de la Práctica 4: [`informe-practica-4.md` en el commit `49b544f`](https://github.com/ciriarte-dev/smartpark-iot-practice-4-aws-alexa/blob/49b544f/docs/informe-practica-4.md). La copia local de [`informe-practica-4.md`](informe-practica-4.md) es anterior a la sesión de pruebas del 22-Nov; los resultados, fallas, desviaciones, costo y recomendaciones de la P4 se citan del informe entregado.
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
| Hojas de registro (una por prueba nueva) y checklist | [`evidencias/hojas-registro/`](evidencias/hojas-registro/) |
| Logs serie, exportaciones de DynamoDB y CloudWatch, videos y capturas | `docs/evidencias/proyecto-final/` <!-- PENDIENTE (Isabella, con los datos de mañana): crear y subir tras la sesión de pruebas. --> |
| Salidas de las pruebas automáticas | [`evidencias/proyecto-final/pruebas-automaticas/`](evidencias/proyecto-final/pruebas-automaticas/); las de la P4 en [`evidencias/pruebas-automaticas/`](evidencias/pruebas-automaticas/) |
| Foto del montaje | [Montaje de la P4](evidencias/montaje/foto-circuito-protoboard.jpeg) (2.3) <!-- PENDIENTE (Henry, antes de las pruebas): foto del prototipo final en docs/evidencias/montaje/. --> |
| Muestra de datos de DynamoDB | P4: [`historial-muestra.csv`](evidencias/pruebas/PF-04/historial-muestra.csv), [`historial-barrera.csv`](evidencias/pruebas/PF-04/historial-barrera.csv) (5.3) |
| Capturas del reporte | [`evidencias/proyecto-final/reportes/`](evidencias/proyecto-final/reportes/) (9.6) |
| Evidencias de la P4 | [`evidencias/pruebas/`](evidencias/pruebas/) |

### 9.4 Configuraciones exportadas

| Configuración | Archivo |
|---|---|
| Plantilla del objeto (sin secretos) | [`config.example.h`](../include/config.example.h), [`secrets.example.h`](../include/secrets.example.h) |
| Política de AWS IoT | [`aws-iot-policy.example.json`](aws-iot-policy.example.json), [`device-publish-policy.example.json`](../aws/history/device-publish-policy.example.json) |
| Regla de AWS IoT | [`iot-rule.example.json`](../aws/history/iot-rule.example.json), [`iot-invoke-permission.example.json`](../aws/history/iot-invoke-permission.example.json) |
| Roles IAM | [`lambda/iam/`](../lambda/iam/), [`processor-execution-policy.example.json`](../aws/history/processor-execution-policy.example.json) |
| Tabla de DynamoDB | [`table.example.json`](../aws/history/table.example.json) |
| Modelo de la skill | [`es-US.smartpark-v2.final.json`](../alexa/es-US.smartpark-v2.final.json) |
| Acceso a datos de los reportes | [`export_history.py`](../reports/powerbi/export_history.py), [README de Power BI](../reports/powerbi/README.md) <!-- PENDIENTE (Henry, antes de las pruebas; O4): plantilla de la política de solo lectura. --> |

### 9.5 Diagramas

| # | Diagrama | Imagen | Fuente |
|---|---|---|---|
| 01 | Bloques | [PNG](diagrams/proyecto-final/01-bloques.png) | [`.mmd`](diagrams/proyecto-final/01-bloques.mmd) |
| 02 | Arquitectura | [PNG](diagrams/proyecto-final/02-arquitectura.png) | [`.html`](diagrams/proyecto-final/02-arquitectura.html) |
| 03 | Circuito (P4) | [PNG](diagrams/03-circuito.png) | [`.excalidraw`](diagrams/03-circuito.excalidraw) |
| 04 | Clases del firmware | [PNG](diagrams/proyecto-final/04-clases-firmware.png) | [`.mmd`](diagrams/proyecto-final/04-clases-firmware.mmd) |
| 05 | Clases de las Lambdas (P4) | [PNG](diagrams/05-clases-lambdas.png) | [`.mmd`](diagrams/05-clases-lambdas.mmd) |
| 06, 07b, 08, 09, 10 | Secuencias sin cambios (P4) | [06](diagrams/06-secuencia-consulta.png) · [07b](diagrams/07b-secuencia-modo.png) · [08](diagrams/08-secuencia-almacenamiento.png) · [09](diagrams/09-secuencia-edge-plaza.png) · [10](diagrams/10-secuencia-edge-bloqueo.png) | `.mmd` junto a cada imagen |
| 07 | Orden de barrera por voz | [PNG](diagrams/proyecto-final/07-secuencia-comando.png) | [`.mmd`](diagrams/proyecto-final/07-secuencia-comando.mmd) |
| 11, 11b | Modo de control y barrera automática | [11](diagrams/proyecto-final/11-estados-control.png) · [11b](diagrams/proyecto-final/11b-estados-barrera.png) | [`11.mmd`](diagrams/proyecto-final/11-estados-control.mmd) · [`11b.mmd`](diagrams/proyecto-final/11b-estados-barrera.mmd) |
| 12, 13 | Plaza y modelo de datos (P4) | [12](diagrams/12-estados-plaza.png) · [13](diagrams/13-modelo-datos.png) | `.mmd` junto a cada imagen |
| 14a, 14b | Red WiFi y sesión AWS | [14a](diagrams/proyecto-final/14a-arranque-wifi.png) · [14b](diagrams/proyecto-final/14b-sesion-aws.png) | [`14a.mmd`](diagrams/proyecto-final/14a-arranque-wifi.mmd) · [`14b.mmd`](diagrams/proyecto-final/14b-sesion-aws.mmd) |
| 15 | Apertura y cierre automáticos | [PNG](diagrams/proyecto-final/15-secuencia-edge-automatica.png) | [`.mmd`](diagrams/proyecto-final/15-secuencia-edge-automatica.mmd) |
| 16 | Flujo de datos hacia los reportes | [PNG](diagrams/proyecto-final/16-flujo-reportes.png) | [`.mmd`](diagrams/proyecto-final/16-flujo-reportes.mmd) |
| 17 | Configuración de red por portal cautivo | [PNG](diagrams/proyecto-final/17-secuencia-portal.png) | [`.mmd`](diagrams/proyecto-final/17-secuencia-portal.mmd) |
| 18 | Vinculación con PIN | [PNG](diagrams/proyecto-final/18-secuencia-vinculacion.png) | [`.mmd`](diagrams/proyecto-final/18-secuencia-vinculacion.mmd) |

### 9.6 Reportes

- Reporte: [`SmartPark_Reportes.pbix`](../reports/powerbi/SmartPark_Reportes.pbix) y su exportación en [PDF](../reports/powerbi/SmartPark_Reportes.pdf).
- Modelo y páginas: [`modelo-y-tablas-powerbi.md`](../reports/powerbi/modelo-y-tablas-powerbi.md); diccionario de datos: [`diccionario.md`](../reports/powerbi/diccionario.md).

- Capturas de las 6 páginas, exportadas del PDF con los **datos de la P4** (84 eventos, 19 al 22 de noviembre):

| Página | Captura |
|---|---|
| 1 · Resumen ejecutivo | [pagina-1.png](evidencias/proyecto-final/reportes/pagina-1.png) |
| 2 · Ocupación por plaza y hora | [pagina-2.png](evidencias/proyecto-final/reportes/pagina-2.png) |
| 3 · Barrera por origen | [pagina-3.png](evidencias/proyecto-final/reportes/pagina-3.png) |
| 4 · Saturación | [pagina-4.png](evidencias/proyecto-final/reportes/pagina-4.png) |
| 5 · Permanencia | [pagina-5.png](evidencias/proyecto-final/reportes/pagina-5.png) |
| 6 · Calidad de datos | [pagina-6.png](evidencias/proyecto-final/reportes/pagina-6.png) |

<!-- PENDIENTE (Isabella, con los datos de mañana): regenerar el reporte con los datos del Proyecto Final, reemplazar el PDF y las 6 capturas. -->

### 9.7 Verificación contra el enunciado

Cada exigencia de [`Proyecto_final.md`](../Proyecto_final.md) y dónde se cumple. ✅ en el informe o el repositorio · ⚠️ parcial · ⬜ depende de la sesión de pruebas.

| Fuente | Exigencia | Dónde | Estado | Qué falta |
|---|---|---|---|---|
| §2 | Objeto inteligente con sensores y actuadores, *Thing* y Shadow | 1.1, 1.2, 2.8 | ✅ | — |
| §2 | Red parametrizable con portal WiFiManager | RF16: 1.3, 2.7, 3.2 | ✅ | Pulsador opcional (D3) |
| §2 | Skill en el simulador y Lambda backend | 2.12, 3.4, 2.10 | ✅ | — |
| §2 | Reglas de IoT + Lambda + DynamoDB | 2.9, 2.10 | ✅ | — |
| §2 | Reportes con datos reales del prototipo | RF17: 2.13, 9.6 | ⚠️ | Hoy con datos de la P4 (Isabella) |
| §2 | Prototipo | 2.3 | ⚠️ | Foto del prototipo final (Henry) |
| §2 | LEDs no únicos, ultrasónico justificado, ≤ 12 V DC | 1.1 (restricciones), 1.2 | ✅ | Fuente del servo (O3) |
| §2.1 | RF1–RF15 de las prácticas | 1.3, 1.5 | ✅ diseño · ⬜ medición | 5.1 |
| §2.1 | RF16 portal, persistencia y reapertura | 1.3, 2.7, 3.2, PF-05 | ✅ diseño · ⬜ medición | Resultado de PF-05 |
| §2.1 | RF17 filtros por *Thing* y fecha, indicadores | 2.13, PF-08 | ✅ diseño · ⬜ medición | Datos del Proyecto Final |
| §2.1 | RF18 flujo documentado y frecuencia | 1.3, 2.13, 3.5, RNF14 | ✅ | Confirmar la frecuencia (Isabella) |
| §2.1 | RF19 tabla de observaciones | 6 | ⚠️ | 16 filas pendientes |
| §2.2 | Estabilidad ≥ 30 min | RNF1, PNF-05 | ⬜ | Resultado de PNF-05 |
| §2.2 | Configuración de red: tiempo y clave incorrecta | RNF13, PF-05, PNF-03 | ⬜ | Resultados de PF-05 y PNF-03 |
| §2.2 | Actualidad de los reportes | RNF14, PNF-06 | ⬜ | Resultado de PNF-06 |
| §2.2 | Costo ampliado (herramienta y acceso a datos) | RNF11, 5.7 | ✅ cálculo | Licencia de Power BI (Isabella) |
| §2.2 | ≥ 10 repeticiones con media y máximo | 1.4, 4.1, 4.3 | ✅ plan · ⬜ datos | — |
| §2.2 | Integridad por identificador | RNF7, 4.1, 5.3 | ✅ plan · ⬜ datos | A1 (Henry) |
| §2.2 | Objeto físico; lo no medido es "No verificado" | 4.1 | ✅ | — |
| §2.2 | Evidencias en el repositorio | 9.3 | ⚠️ | Subir las de la sesión (Isabella) |
| §2.2 | Código legible, modular, POO, Lambdas por responsabilidad | 3.1 | ✅ | — |
| §2.2 | Mínimo privilegio aplicado o justificado | 3.3 | ⚠️ | Políticas de la consola (O4, Henry) |
| §3.2 | Caso de uso final y ampliación | 1.1 | ✅ | — |
| §3.2 | RF1–RF19 y RNF con valores medibles | 1.3, 1.4 | ✅ | — |
| §3.2 | Diagramas de la P4 actualizados: bloques, arquitectura, circuito, clases, secuencia, lógica de control | 2.1–2.6 | ✅ | Circuito si cambia el montaje (Henry) |
| §3.2 | Arranque y configuración de red | 2.7 (14a, 14b, 17) | ✅ | — |
| §3.2 | Diseño de reportes: indicador → decisión → patrón → flujo | 2.13, 2.9 | ✅ | — |
| §3.2 | Implementación del portal y de los reportes | 3.2, 3.5 | ✅ | — |
| §3.2 | Pruebas con las condiciones de §2.2 | 4.1–4.5 | ✅ plan · ⬜ datos | 4.2–4.4 |
| §3.2 | Indicadores obtenidos en los reportes | 5.4 | ⬜ | Datos de la sesión |
| §3.2 | Conclusiones, recomendaciones y anexos | 7, 8, 9 | ⚠️ | Conclusiones medidas |
| §3.2 | Sin notas pendientes en la versión final | Todo el informe | ⬜ | Quitar los `PENDIENTE` en la entrega |
| §4.2 | Especificación completa del Shadow | 2.8 | ✅ | — |
| §4.2 | Diseño de las reglas de AWS IoT | 2.10 | ✅ | — |
| §4.2 | Modelo de DynamoDB coherente con los patrones de acceso | 2.9 | ✅ | — |
| §4.2 | Diseño de la skill | 2.12, 18 en 2.5 | ✅ | — |
| §4.2 | Edge / Nube, frecuencia de reporte y herramienta justificadas | 2.6, 2.11, 2.13 | ✅ | — |
| §4.2 | Sin secretos expuestos | 3.3 | ⚠️ | Endpoint en la plantilla (O13, Henry) |
| §4.2 | Frases de la skill, portal, almacenamiento, cada regla y reportes en las pruebas | 4.1 (cobertura) | ✅ plan · ⬜ datos | — |
| §4.2 | Análisis de errores | 4.4 | ✅ guía · ⬜ fichas | Fichas de la sesión |
| §4.2 | Análisis crítico Edge / Nube y de las decisiones | 5.5, 2.13 | ⚠️ | Tiempos del Proyecto Final |
| §5 | Modelo de la skill, política IoT, regla SQL y acción, roles IAM, tabla, plantilla del objeto | 9.4 | ✅ | — |
| §5 | Configuración del acceso a datos de los reportes | 3.5, 9.4 | ⚠️ | Plantilla de la política de solo lectura (O4, Henry) |
| §5 | Reportes: archivo, PDF y capturas | 9.6 | ⚠️ | Regenerar con datos del Proyecto Final (Isabella) |
| §5 | Fotos del prototipo y evidencias de las pruebas | 9.3 | ⚠️ | Foto final (Henry); evidencias de la sesión (Isabella) |
| §5 | Muestra de los datos almacenados en DynamoDB | 5.3, 9.3 | ⚠️ | Muestra de la sesión (Isabella) |
| §5 | Commits de cada integrante con su cuenta | O14 | ⬜ | Resumen de commits en la entrega (Carlos) |
