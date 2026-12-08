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

**Commit evaluado:** <!-- PENDIENTE: hash del último commit de main antes de la entrega. Lo aporta Carlos en la pasada final (Sesión 6). -->

**Convención de estados:** ✅ Cumple · ⚠️ Cumple parcialmente · ❌ No cumple · 🔬 Verificado solo con prueba automática · ⬜ No verificado · — No aplica.

**Informe anterior:** [Práctica 4](informe-practica-4.md) (base de este informe; no se modifica).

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
| Skill de Alexa | 16 intents propios | Los mismos 16 intents (2.12) <!-- PENDIENTE: actualizar si Henry implementa el formato V2 (orden_barrera, origen "voz"); ver O1 en la sección 6. --> |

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
- Todo el montaje opera a 5 V y 3,3 V (≤ 12 V DC). <!-- PENDIENTE: confirmar con el grupo si el servo ya tiene fuente de 5 V propia con masa común y capacitor (O3). Hoy no se puede comprobar en el repositorio. -->

### 1.2 Justificación de los objetos, sensores y actuadores

**Cantidad de objetos: uno.** El caso de uso es un parqueo con una sola entrada. Un ESP32 alcanza para todo el hardware: 4 IR, 8 LEDs, el servo, el HC-SR04 (TRIG y ECHO) y la LCD por I²C usan 17 GPIO ([`config.example.h`](../include/config.example.h#L42-L75)). La regla del Edge necesita en el mismo controlador las plazas (IR) y la entrada (HC-SR04): la barrera decide sin pasar por la red y sigue operando sin conexión. Un segundo objeto (por ejemplo, una barrera de salida) no agrega información para los reportes de este caso y duplicaría el costo de hardware y de AWS. El sistema ya admite más parqueos: la tabla usa `thingName` como clave de partición (2.9) y el reporte filtra por *Thing* (2.13).

| Componente | Cantidad | Variable / acción | Por qué esa cantidad y tipo | Alternativas descartadas |
|---|---|---|---|---|
| Sensor IR de reflexión (digital) | 4 (uno por plaza) | Plaza ocupada / libre | La disponibilidad se decide **por plaza**: un sensor por plaza permite contar y saber cuál está libre. Es digital y sin contacto. El antirrebote por software (50–1000 ms) filtra el ruido. | Contador único en la entrada (pierde la plaza concreta y acumula error); ultrasónico por plaza (más caro, 2 GPIO por plaza). |
| HC-SR04 (ultrasónico) | 1 (frente a la barrera) | Distancia y presencia en la entrada (umbral de 15 cm con histéresis de 3 cm) | Responde algo que los IR no ven: **si hay un vehículo esperando en la barrera**. En el Proyecto Final decide la apertura automática y confirma la entrada libre antes de cerrar. | Un quinto IR en la entrada (da sí/no, sin distancia ni umbral configurable). |
| Servo SG90 | 1 | Barrera 0° (cerrada) ↔ 90° (abierta) | Dos posiciones con una sola señal PWM. Es el actuador que no es LED que exige el enunciado. | Motor DC con puente H (necesita finales de carrera); solenoide (carrera corta, consumo sostenido). |
| LED rojo + LED verde | 8 (2 por plaza) | Indicación local de ocupación | El conductor ve desde la entrada qué plaza está libre. Ambos apagados indica `desconocido`. | LED RGB (más pines o un driver). |
| LCD 16×2 con PCF8574 | 1 | Plazas libres y ocupadas; `APERTURA BLOQ.` o `PARQUEO LLENO` | Explica en el sitio el motivo de un bloqueo, también sin conexión. El módulo I²C usa 2 GPIO. | Solo LEDs (no explican el bloqueo). |

**Reapertura del portal.** Hoy el portal se vuelve a abrir por Serial (USB) con `WIFI_CONFIG` o `WIFI_RESET CONFIRM` ([`main.cpp`](../src/main.cpp#L117-L119)), o se abre solo cuando falla la red guardada ([`WifiProvisioning::step()`](../src/WifiProvisioning.cpp#L133-L137)). El firmware no tiene un pulsador. <!-- PENDIENTE: el grupo decide si agrega un pulsador de reapertura (lo sugiere RF16 y lo pide la rúbrica del prototipo). Si se agrega: fila en esta tabla, GPIO y diagrama de circuito (Henry: firmware; montaje: grupo). Si no: justificar aquí. -->

### 1.3 Requerimientos funcionales

RF1–RF9 vienen de la P3 y RF10–RF14 de la P4, aplicados al sistema final. RF15 (mockups) queda reemplazado por RF17. El estado de cada RF está en 5.1; las pruebas `PF-xx`, `PNF-xx` y `PA-xx` se definen en 4.1 (numeración nueva: no coincide con la de la P4).

| ID | Requerimiento (verificable) | Implementación |
|---|---|---|
| RF1 | Capturar la distancia cada 500 ms (`SENSOR_INTERVAL_MS`) y el estado de cada plaza muestreando los IR cada 10 ms (`IR_SAMPLE_MS`), con antirrebote configurable de 50 a 1000 ms. | [`UltrasonicSensor::measure()`](../src/UltrasonicSensor.cpp#L11), [`Parking::update()`](../src/Parking.cpp#L35) |
| RF2 | Reportar en `state.reported` la distancia y la presencia de la misma muestra, la barrera, las plazas, los conteos, el modo y los parámetros, por evento y con respaldo cada 30 s (`AWS_REPORT_INTERVAL_MS`). Sin lectura válida, enviar `null` en distancia y presencia. | [`AwsIoTManager::report()`](../src/AwsIoTManager.cpp#L476), [`step()`](../src/AwsIoTManager.cpp#L543) |
| RF3 | Recibir el `delta`, aplicarlo (barrera, modo, antirrebote) y confirmarlo en `reported`. | [`receive()`](../src/AwsIoTManager.cpp#L384), [`applyDesired()`](../src/AwsIoTManager.cpp#L296), [`applyPending()`](../src/AwsIoTManager.cpp#L29) |
| RF4 | Responder por voz las consultas de sensores leyendo `reported` del Thing vinculado, solo con datos de ≤ 180 s, y distinguir un dato desactualizado de uno ausente. | [`sensor_handlers.py`](../lambda/handlers/sensor_handlers.py), [`ShadowService.get_reported_fields`](../lambda/services/shadow_service.py#L38) |
| RF5 | Abrir y cerrar la barrera por voz escribiendo en `desired`. | [`barrier_handlers.py`](../lambda/handlers/barrier_handlers.py), [`set_barrier`](../lambda/services/shadow_service.py#L79) <!-- PENDIENTE: hoy escribe desired.barrera (V1). Si Henry pasa a orden_barrera (V2), actualizar el enlace (O1). --> |
| RF6 | Responder el estado reportado de la barrera. | [`EstadoBarreraHandler`](../lambda/handlers/barrier_handlers.py#L27) |
| RF7 | Vincular usuario ↔ Thing con PIN temporal (300 s, 3 intentos) que persiste entre sesiones. | [`binding_handlers.py`](../lambda/handlers/binding_handlers.py), [`dynamodb_service.py`](../lambda/services/dynamodb_service.py) |
| RF8 | Resolver el Thing por `context.System.user.userId` y guiar al usuario si no hay vinculación. | [`bound_device()`](../lambda/handlers/common.py#L13) |
| RF9 | Validar que el Thing exista y permitir cambiar y eliminar la vinculación por voz. | [`CambiarVinculacionHandler`, `DesvincularParqueoHandler`](../lambda/handlers/binding_handlers.py#L30) |
| RF10 | Disparar la regla `SmartParkHistoryIngest` con cada mensaje de `smartpark/+/history/v1` e invocar `SmartParkHistoryProcessor`. | [`iot-rule.example.json`](../aws/history/iot-rule.example.json), [`HistoryPublisher::publish()`](../src/HistoryPublisher.cpp#L135) |
| RF11 | Validar tipos, rangos y coherencia; descartar los eventos inválidos sin guardarlos; agregar `thingName`, `schemaVersion` y `receivedAt`; guardar `sample` y `occupancy_changed` en `SmartParkHistory` sin duplicados por `eventId`. | [`validate_event()`](../lambda/history_lambda_function.py#L87), [`lambda_handler`](../lambda/history_lambda_function.py#L115) |
| RF12 | Registrar cada cambio de la barrera (`barrier_changed`) con su origen: `voz`, `edge`, `nube` o `legado`. | [`HistoryPublisher::observeBarrier()`](../src/HistoryPublisher.cpp#L81), [`validate_barrier()`](../lambda/history_lambda_function.py#L74) <!-- PENDIENTE: la skill escribe V1 y el firmware registra la voz como "legado" (O1, Henry). --> |
| RF13 | Lógica automática en el Edge (reglas E1–E6, detalle abajo). | [`Parking`](../src/Parking.cpp), [`AutomaticBarrier`](../include/AutomaticBarrier.h), [`applyPending()`](../src/AwsIoTManager.cpp#L29), [`loop()`](../src/main.cpp#L142), [`ParkingDisplay::update()`](../src/ParkingDisplay.cpp#L50) |
| RF14 | Reportar `modo` y `parametros_auto.antirrebote_ir_ms` en `reported`, y consultarlos y cambiarlos por voz a través de `desired`. | [`parking_handlers.py`](../lambda/handlers/parking_handlers.py), [`set_mode`, `set_debounce`](../lambda/services/shadow_service.py#L84), [`applyDesired()`](../src/AwsIoTManager.cpp#L296) |
| RF15 | Reemplazado por RF17 (los mockups de la P4 se implementaron en Power BI). | — |
| RF16 | Sin red guardada o si la red guardada falla durante 15 s, abrir el portal `SmartPark-Config` (WPA2, 180 s). Guardar en NVS solo un perfil que logró conectarse. Reintentar la red guardada cada 30 s. Reabrir el portal sin reprogramar (`WIFI_CONFIG`, `WIFI_RESET CONFIRM`). El control local sigue activo durante el portal. | [`WifiProvisioning::begin()`](../src/WifiProvisioning.cpp#L21), [`step()`](../src/WifiProvisioning.cpp#L115), [`saveConnectedProfile()`](../src/WifiProvisioning.cpp#L99), [`AwsIoTManager::networkStep()`](../src/AwsIoTManager.cpp#L189), [`SerialCommands.h`](../include/SerialCommands.h) <!-- PENDIENTE: pulsador de reapertura (ver 1.2). --> |
| RF17 | Reporte en Power BI con datos reales de `SmartParkHistory`, filtros por *Thing* (`DimDispositivo`) y por rango de fechas (`DimCalendario`), e indicadores de ocupación, saturación, permanencia, aperturas por origen y calidad de datos. | [`SmartPark_Reportes.pbix`](../reports/powerbi/SmartPark_Reportes.pbix), [`modelo-y-tablas-powerbi.md`](../reports/powerbi/modelo-y-tablas-powerbi.md), [`medidas-smartpark.tmdl`](../reports/powerbi/medidas-smartpark.tmdl) <!-- PENDIENTE: hoy el reporte usa 84 eventos de la P4 (19–22 nov) sin origen "voz". Isabella regenera el reporte con datos del Proyecto Final. --> |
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

RNF1–RNF12 vienen de la P4. Se actualizan para cumplir las condiciones de §2.2 del enunciado: ≥ 10 repeticiones por medición de tiempo, con media y máximo; integridad por identificador; objeto físico; evidencia en el repositorio. RNF13 y RNF14 son nuevos. Lo que no se mida se declara ⬜ No verificado.

| ID | Atributo | Valor declarado | Método de medición (origen de tiempo) | Prueba |
|---|---|---|---|---|
| RNF1 | Estabilidad prolongada | ≥ 30 min continuos del sistema completo (objeto, AWS, Alexa, reportes): 0 reinicios, 0 bloqueos, 0 reconexiones no provocadas. Los datos de ese periodo aparecen en el reporte. La sesión debe empezar con el ESP32 recién reiniciado, porque la conexión con AWS se corta a los 60 min acumulados. | Log serie completo con la hora del PC (banner `=== SmartPark V2` y `reconexiones=` de `STATUS`); eventos del periodo en DynamoDB y en Power BI. | PNF-01 |
| RNF2 | Exactitud HC-SR04 | Error absoluto máximo ≤ 1 cm a 10, 20 y 30 cm. | Regla + ≥ 10 lecturas `DISTANCE` por distancia; media y máximo del error. | PNF-01 |
| RNF3 | Exactitud IR | ≥ 95 % de transiciones correctas (≥ 38 de 40: 5 entradas y 5 salidas por plaza). | Conteo frente a los LEDs y a los ítems `occupancy_changed` por `eventId`. | PF-03 |
| RNF4 | Respuesta por voz | ≤ 3,0 s desde el fin de la frase hasta el fin del movimiento estimado del servo. | Video ≥ 30 fps con el simulador y el servo en el mismo cuadro; tiempos en décimas de segundo; ≥ 10 repeticiones; media y máximo. | PF-02 |
| RNF5 | Frecuencia de reporte | Shadow: por evento y respaldo cada 30 s; separación mínima de 10 s salvo control y presencia; ≤ 1000 solicitudes/día (200 reservadas a control). Histórico: muestra cada 300 s y ≤ 1 publicación cada 10 s. | Intervalos entre `AWS UPDATE` del log serie; intervalos entre ítems `sample` en DynamoDB. | PF-04 |
| RNF6 | Reconexión y sincronización | Tras un corte de 45 s, MQTT reconecta en ≤ 60 s y un `desired.modo` escrito durante el corte llega a `reported` en ≤ 70 s, ambos desde que vuelve la red. | Log serie (`STATUS` al restaurar → `AWS MQTT/TLS conectado` → primer `AWS UPDATE`) y `update/accepted`; ≥ 10 cortes; media y máximo. | PF-06 |
| RNF7 | Integridad del almacenamiento | ≥ 99 % de los eventos publicados en `SmartParkHistory` (valor de la P4), verificado por identificador; 100 % de los inválidos descartados. | El `eventId` es `bootId-seq`, con `seq` consecutivo desde 1 en cada arranque ([`encode()`](../src/HistoryPublisher.cpp#L98-L103), [`enqueue()`](../src/HistoryPublisher.cpp#L41)). En la exportación de DynamoDB, cada `seq` de 1 al último debe estar presente: un hueco es un evento perdido. Se contrasta con `Historico: MQTT local` de `STATUS`. | PF-04 |
| RNF8 | Latencia de almacenamiento | ≤ 5 s desde `receivedAt` hasta el fin del `PutItem` (CloudWatch). Complementario: `receivedAt − occurredAt` ≤ 15 s. | Atributos del ítem y log de CloudWatch exportado al repositorio; ≥ 20 eventos; media y máximo. | PF-04 |
| RNF9 | Respuesta de la lógica automática | IR → LED ≤ 0,3 s. Vehículo en la entrada → fin de la apertura automática ≤ 2,7 s (3 lecturas de 500 ms + 0,5 s de desfase + 0,7 s de recorrido). Ausencia → fin del cierre automático ≤ 1,2 s (0,5 s + 0,7 s). | Video ≥ 30 fps; ≥ 10 repeticiones de cada caso; media y máximo. | PF-03 |
| RNF10 | Operación sin conexión | E1–E6 siguen operando. Los eventos se encolan en RAM (8 de barrera, 16 de plazas, 1 muestra) y se envían al reconectar; se pierden si la cola se llena o el ESP32 se reinicia. | Cortes de red con el objeto físico; transiciones durante el corte frente a los `seq` recibidos al reconectar. | PF-06 |
| RNF11 | Costo | Costo mensual de un Thing < 0,30 USD sin capa gratuita (cálculo de la P4), más el costo de la herramienta de reportes y del acceso a datos. | Cálculo con las frecuencias del código y las tarifas vigentes (5.7). | 5.7 <!-- PENDIENTE: confirmar con Isabella la licencia usada (Power BI Desktop gratuito o Power BI Service). --> |
| RNF12 | Seguridad | Sin certificados, claves, endpoint real ni *access keys* en el repositorio. TLS mutuo X.509. Mínimo privilegio en la política de IoT, en los roles de cada Lambda y regla, y en el acceso de los reportes (solo `DescribeTable` y `Query`). Portal con clave WPA2 de 8 a 63 caracteres. | Revisión de `git ls-files`, `.gitignore` y plantillas; políticas exportadas (3.3). | PA-03, 3.3 |
| RNF13 | Configuración de red | ≤ 60 s desde que se guarda la red en el portal hasta `AWS MQTT/TLS conectado`. Con una clave incorrecta, el portal sigue abierto y el perfil anterior se conserva. Con la red ausente, el portal se abre a los 15 s (una vez por corte), dura 180 s y luego se reintenta la red cada 30 s. En todos los casos, E1–E6 siguen operando. | Log serie (`WiFi: perfil validado y guardado`, `AWS MQTT/TLS conectado`) y cronómetro desde "Guardar"; ≥ 10 configuraciones; media y máximo. Casos de clave incorrecta, red ausente, reinicio (persistencia) y reapertura. | PF-05 |
| RNF14 | Actualidad de los reportes | ≤ 24 h entre que un dato se guarda en DynamoDB y aparece en el reporte (una exportación diaria). En la demo, ≤ 5 min (exportación + **Actualizar** en Power BI). | `receivedAt` del último evento frente a la hora de la exportación (`resumen.json`) y a la hora de actualización del reporte. Las ≥ 10 repeticiones (media y máximo) se hacen en la sesión de pruebas previa; en la demo se muestra una vez con los datos generados en vivo. | PF-07 <!-- PENDIENTE: Isabella confirma la frecuencia real de actualización (el README la llama "propuesta"). --> |

**Justificación de los valores.** 3 s es lo que un usuario espera tras la respuesta de Alexa antes de repetir la orden. 0,3 s es imperceptible para quien mira el LED. Los tiempos de E5 y E6 salen del muestreo (`SENSOR_INTERVAL_MS`) y del recorrido estimado (`SERVO_TRAVEL_MS`). Los 5 s de almacenamiento bastan para reportes que se consultan después. Los 60/70 s de RNF6 salen del *backoff* del código ([`failedAttempt()`](../src/AwsIoTManager.cpp#L232)). Los 60 s de RNF13 suman la prueba de la red en el portal (hasta 10 s), NTP y el handshake TLS. Las 24 h de RNF14 alcanzan para decisiones de horarios y tarifas, que no se toman en tiempo real.

### 1.5 Trazabilidad de los requerimientos

| Req. | Componente / clase / archivo | Diagrama | Prueba |
|---|---|---|---|
| RF1 | `UltrasonicSensor`, `Parking` | 2.1, 2.4, 2.6 | PNF-01, PF-03, PA-02 |
| RF2 | `AwsIoTManager::report()` | 2.5, 2.8, 2.11 | PF-01, PF-04, PA-02 |
| RF3 | `AwsIoTManager::applyDesired()` / `applyPending()` | 2.5, 2.8 | PF-02, PF-06, PA-02 |
| RF4–RF6 | `sensor_handlers`, `barrier_handlers`, `ShadowService` | 2.4, 2.5, 2.12 | PF-01, PF-02, PA-03 |
| RF7–RF9 | `binding_handlers`, `DynamoDBService`, `SmartParkPairingAdmin` | 2.2, 2.9, 2.12 | PF-01, PA-03 |
| RF10 | `HistoryPublisher`, regla `SmartParkHistoryIngest` | 2.2, 2.5, 2.10 | PF-04, PA-02 |
| RF11 | `history_lambda_function.validate_event()` | 2.5, 2.9 | PF-04, PA-03 |
| RF12 | `HistoryPublisher::observeBarrier()`, `validate_barrier()` | 2.5 | PF-02, PF-04, PA-03 |
| RF13 | `Parking`, `AutomaticBarrier`, `applyPending()`, `ParkingDisplay` | 2.5, 2.6 | PF-03, PF-06, PA-02 |
| RF14 | `parking_handlers`, `ShadowService.set_mode/set_debounce`, `applyDesired()` | 2.5, 2.8, 2.12 | PF-01, PF-06, PA-03 |
| RF16 | `WifiProvisioning`, `AwsIoTManager::networkStep()`, `SerialCommands` | 2.3, 2.4, 2.7 | PF-05, PA-02 |
| RF17 | Power BI: `DimDispositivo`, `DimCalendario`, medidas DAX | 2.13 | PF-07 |
| RF18 | `export_history.py`, Power Query | 2.2, 2.9, 2.13 | PF-07 |
| RF19 | Tabla de la sección 6 | — | Evidencia de cada fila |
| RNF1–RNF14 | ver 1.4 | 2.6, 2.7, 2.11 | PNF-01, PF-02 a PF-07, PA-01 a PA-03, 3.3, 5.7 |

## 2. Análisis y Diseño

### 2.1 Diagrama de bloques

<!-- PENDIENTE: copia en docs/diagrams/proyecto-final/01-bloques.mmd con el portal cautivo y la alimentación de 5 V del servo. Responsable: Carlos (Sesión 2). -->

### 2.2 Diagrama de arquitectura

<!-- PENDIENTE: arquitectura por capas (objeto → AWS IoT Core → Lambdas → DynamoDB → Power BI / Alexa) con la skill stack-diagram; nuevo docs/diagrams/proyecto-final/02-arquitectura. Responsable: Carlos (Sesión 2). -->

### 2.3 Diagrama de circuito

<!-- PENDIENTE: copia en docs/diagrams/proyecto-final/03-circuito.excalidraw con la fuente de 5 V del servo, masa común, capacitor y pulsador (si se agrega). Montaje real a confirmar con el grupo (O3). Responsable: Carlos (Sesión 2). -->

### 2.4 Diagramas de clases

<!-- PENDIENTE: copias en docs/diagrams/proyecto-final/ de 04-clases-firmware (WifiProvisioning, AutomaticBarrier) y 05-clases-lambdas. Fuente: include/, lambda/. Responsable: Carlos (Sesión 2). -->

### 2.5 Diagramas de secuencia

<!-- PENDIENTE: copias en docs/diagrams/proyecto-final/ de 06–10, actualizadas al sistema final (V2 de la skill, cierre automático, order_rejected si se implementa). Responsable: Carlos (Sesión 2). -->

### 2.6 Lógica de control (Edge / Nube)

<!-- PENDIENTE: estados de control, plaza y barrera (11, 11b, 12) con el cierre automático; justificación de la ubicación Edge / Nube. Fuente: src/Parking.cpp, include/AutomaticBarrier.h. Responsable: Carlos (Sesión 2). -->

### 2.7 Arranque y configuración de red

![Arranque y configuración de red](diagrams/proyecto-final/14-arranque-red.png)

Fuente: [`14-arranque-red.mmd`](diagrams/proyecto-final/14-arranque-red.mmd).

<!-- PENDIENTE: explicación del diagrama (portal cautivo, reconexión MQTT, reapertura del portal, portal no disponible sin WIFI_CONFIG_AP_PASSWORD). Fuente: src/WifiProvisioning.cpp, src/AwsIoTManager.cpp, docs/rf16-wifimanager.md. Responsable: Carlos (Sesión 2). -->

### 2.8 Especificación del documento Shadow

<!-- PENDIENTE: estructura desired / reported final, incluido orden_barrera (V2). Fuente: src/AwsIoTManager.cpp, informe-practica-4.md §2.7. Responsable: Carlos (Sesión 2). -->

### 2.9 Modelo de datos de DynamoDB

<!-- PENDIENTE: tablas, claves e índices frente a los patrones de acceso de los reportes. Fuente: docs/diagrams/13-modelo-datos.mmd, lambda/, aws/history/. Responsable: Carlos (Sesión 2). -->

### 2.10 Reglas de AWS IoT y funciones Lambda

<!-- PENDIENTE: SQL de las reglas, acciones y responsabilidad de cada Lambda. Fuente: aws/, lambda/. Responsable: Carlos (Sesión 2). -->

### 2.11 Política de reporte

<!-- PENDIENTE: cuándo publica el objeto (por cambio, periódico, presupuesto del Shadow) y justificación de la frecuencia. Fuente: include/ShadowBudget.h, src/HistoryPublisher.cpp. Responsable: Carlos (Sesión 2). -->

### 2.12 Diseño de la skill de Alexa

<!-- PENDIENTE: intents, slots y frases del modelo final. Fuente: alexa/es-US.smartpark-v2.final.json, lambda/handlers/. Responsable: Carlos (Sesión 2). -->

### 2.13 Diseño de reportes y dashboards

<!-- PENDIENTE: tabla indicador → decisión que apoya → consulta / patrón de acceso de DynamoDB → flujo hasta Power BI (RF18); justificación de Power BI frente a alternativas. Fuente: docs/mockups/, reports/powerbi/. Responsable: Carlos (Sesión 2). -->

## 3. Desarrollo e Implementación

### 3.1 Estructura del código

<!-- PENDIENTE: organización de src/, include/, lambda/, alexa/, reports/ y convenciones. Responsable: Carlos (Sesión 3). -->

### 3.2 Portal cautivo (WiFiManager)

<!-- PENDIENTE: AP, tiempos, persistencia en NVS, comandos serie y mecanismo de reapertura; parámetros propios si existen. Fuente: include/WifiProvisioning.h, src/WifiProvisioning.cpp, docs/rf16-wifimanager.md. Responsable: Carlos (Sesión 3). -->

### 3.3 Configuraciones de AWS y permisos

<!-- PENDIENTE: Thing, política de IoT, reglas, roles IAM de cada Lambda y regla, tablas; mínimo privilegio aplicado o justificado (O4). Lo que dependa de la consola lo confirma Henry. Fuente: aws/, lambda/iam/, docs/aws-iot-policy.example.json. Responsable: Carlos (Sesión 3) + Henry. -->

### 3.4 Configuraciones de Alexa

<!-- PENDIENTE: skill, invocación, endpoint Lambda (sin ARN real), vinculación. Fuente: alexa/, docs/alexa-practica-4.md. Responsable: Carlos (Sesión 3). -->

### 3.5 Reportes: herramienta, acceso a datos y permisos

<!-- PENDIENTE: export_history.py (DescribeTable y Query), CSV, Power Query, DAX, tema; frecuencia de actualización y permisos de solo lectura. Fuente: reports/powerbi/. Responsable: Carlos (Sesión 3) + Isabella. -->

## 4. Pruebas y Validaciones

### 4.1 Plan de pruebas y hojas de registro

El plan junta en una sola sesión todas las pruebas que se pueden medir a la vez. Cumple las condiciones de §2.2 del enunciado: cada tiempo se mide **≥ 10 veces** con media y máximo, en décimas de segundo; la integridad se comprueba **por `eventId`**; todo se hace con el **objeto físico**; y la evidencia queda en [`docs/evidencias/proyecto-final/`](evidencias/). Los IDs son nuevos y no coinciden con los de la P4.

| Bloque | ID | Prueba | Requisitos | Repeticiones | Evidencia |
|---|---|---|---|---|---|
| 1 · Ventana de 30 min sin cortes | PF-01 | Skill y vinculación: vincular al inicio; consultas de los intents; cambiar vinculación, desvincular y volver a vincular al final | RF4–RF9, RF14 | 1 por intent | Simulador, CloudWatch de la skill |
| | PF-02 | Barrera por voz en `manual`: 5 *"abrir"* y 5 *"cerrar"* | RF3, RF5, RF6, RF12, RNF4 | 10 | Video ≥ 30 fps |
| | PF-03 | Reglas E1–E6 en `automatico`: 40 transiciones IR, 10 ciclos de apertura y cierre automáticos, E2 con el parqueo lleno, E3 con la entrada ocupada, reapertura de E6 | RF13, RNF3, RNF9 | 40 IR, 10 ciclos | Video, log serie |
| | PF-04 | Almacenamiento: `eventId` publicados frente a la exportación de DynamoDB; latencia; 4 eventos inválidos | RF10–RF12, RNF5, RNF7, RNF8 | Todos los eventos de la ventana | Log serie, DynamoDB, CloudWatch |
| | PNF-01 | Estabilidad de los 30 min y exactitud del HC-SR04 a 10, 20 y 30 cm | RNF1, RNF2 | 30 min; 10 lecturas por distancia | Log serie |
| 2 · Portal | PF-05 | 10 configuraciones de red; clave incorrecta; red ausente (portal a los 15 s, cierre a los 180 s, reintento cada 30 s); persistencia tras reiniciar; reapertura y borrado; E1–E6 durante el portal | RF16, RNF13 | 10 | Log serie, video del celular |
| 3 · Cortes de red | PF-06 | 10 cortes de 45 s con `desired.modo` escrito durante el corte; E5/E6 sin red; cola del histórico; orden vencida (E4) | RF3, RF13, RNF6, RNF10 | 10 | Log serie, `update/accepted` |
| 4 · Reportes | PF-07 | 10 ciclos exportar + **Actualizar**; filtros por Thing y fechas; orígenes `voz` y `edge`; saturación; permiso de solo lectura | RF17, RF18, RNF14 | 10 | Capturas, `resumen.json`, PDF |
| Automáticas | PA-01 a PA-03 | Compilación, pruebas host del firmware y pruebas de las Lambdas y de `reports/powerbi` sobre el código final | RNF12, regresión | 1 | [`pruebas-automaticas/`](evidencias/pruebas-automaticas/) |

**Hojas de registro:** [bloque 1](evidencias/hojas-registro/bloque-1-ventana-30min.md) · [bloque 2](evidencias/hojas-registro/bloque-2-portal.md) · [bloque 3](evidencias/hojas-registro/bloque-3-cortes.md) · [bloque 4](evidencias/hojas-registro/bloque-4-reportes.md) · [checklist](evidencias/hojas-registro/checklist-sesion-pruebas.md).

**Origen de tiempo.** La hora del PC, impresa en el log serie (`pio device monitor -f time`) y visible en cuadro en los videos. Los tiempos de AWS se toman de `receivedAt` y de CloudWatch.

**Condiciones de la sesión.**
- El ESP32 se reinicia antes de cada bloque, porque la conexión con AWS se corta a los 60 min conectados acumulados (1.1).
- La integridad uno a uno de PF-04 usa los `eventId` del log serie (A1, sección 6). Si A1 no está cargado, se usan los huecos de `seq` por `bootId` en la exportación.
- Un requisito que no se mida se declara ⬜ No verificado en 5.1.

### 4.2 Pruebas funcionales

<!-- PENDIENTE: frases de la skill, portal cautivo, almacenamiento, cada regla de control y reportes. Responsable: Isabella (datos) + Carlos (Sesión 4). -->

### 4.3 Pruebas no funcionales

<!-- PENDIENTE: media y máximo de cada medición; estabilidad ≥ 30 min; configuración de red; actualidad de los reportes. Responsable: Isabella (datos) + Carlos (Sesión 4). -->

### 4.4 Análisis de fallas, correcciones y nueva medición

<!-- PENDIENTE: fichas de falla con diagnóstico, corrección y nueva medición (O12). Fuente: informe-practica-4.md §4.4 (F1–F13). Responsable: Equipo + Carlos (Sesión 4). -->

### 4.5 Pruebas automáticas

<!-- PENDIENTE: resultados de test/ y lambda/tests/ sobre el código final. Fuente: docs/evidencias/pruebas-automaticas/. Responsable: Henry / Isabella (ejecución) + Carlos (Sesión 4). -->

## 5. Resultados

### 5.1 Matriz de cumplimiento

<!-- PENDIENTE: estado de RF1–RF19 con la convención de estados y enlace a la evidencia. Responsable: Carlos (Sesión 5). -->

### 5.2 Resultados no funcionales

<!-- PENDIENTE: valor objetivo frente a media y máximo medidos. Responsable: Carlos (Sesión 5). -->

### 5.3 Datos almacenados e integridad por identificador

<!-- PENDIENTE: muestra de DynamoDB y cruce uno a uno por eventId / seq. Fuente: docs/evidencias/, reports/powerbi/data/. Responsable: Isabella (exportación) + Carlos (Sesión 5). -->

### 5.4 Indicadores obtenidos en los reportes

<!-- PENDIENTE: valores reales de cada indicador con datos del proyecto final y la decisión que permiten. Fuente: reports/powerbi/SmartPark_Reportes.pdf actualizado. Responsable: Isabella (reporte) + Carlos (Sesión 5). -->

### 5.5 Análisis de la decisión Edge / Nube

<!-- PENDIENTE: análisis con los tiempos medidos. Responsable: Carlos (Sesión 5). -->

### 5.6 Desviaciones

<!-- PENDIENTE: diferencias entre lo diseñado y lo implementado o medido. Responsable: Carlos (Sesión 5). -->

### 5.7 Costo ampliado

<!-- PENDIENTE: costo de la P4 más la herramienta de reportes y el acceso a datos. Fuente: informe-practica-4.md §5.6. Responsable: Carlos (Sesión 5). -->

## 6. Atención de observaciones de la Práctica 4 (RF19)

O1–O14 son las observaciones de la revisión de la P4 (nota del informe: 14/16). A1–A4 son acciones que el informe de la P4 prometió en [§5.5](informe-practica-4.md#55-desviaciones-y-observaciones) y [§7.1](informe-practica-4.md#71-cambios-técnicos-sobre-la-implementación-actual) y que ninguna observación cubre. Las promesas de [§4.4](informe-practica-4.md#44-análisis-de-fallas-y-correcciones) quedan dentro de O3 y O12. Estado verificado en el código de `main` (`a6c51fe`).

| ID | Observación de la P4 | Acción realizada (o justificación) | Evidencia | Responsable | Estado |
|---|---|---|---|---|---|
| O1 | RF12: la voz se registra como `legado`, porque la skill escribe `desired.barrera` (V1). | Sin cambios: `set_barrier` sigue escribiendo `desired.barrera`. El firmware ya acepta V2 ([`applyDesired()`](../src/AwsIoTManager.cpp#L327-L355)). <!-- PENDIENTE (Henry): set_barrier debe escribir desired.orden_barrera con id, objetivo, origen "voz", solicitada_ms y vence_s; desplegar la Lambda de la skill; registrar un barrier_changed con origin "voz" en DynamoDB. --> | [`set_barrier`](../lambda/services/shadow_service.py#L79-L82) | Henry | ⬜ |
| O2 | El *backoff* duplica la espera hasta 300 s; tras un corte > ≈ 20 min se agotan los 10 intentos y no reconecta sin reiniciar. | Sin cambios: `AWS_RETRY_MAX_MS` sigue en 300 000 ms. Los intentos solo se reinician si cambia el estado de la red ([`networkStep()`](../src/AwsIoTManager.cpp#L201-L207)). <!-- PENDIENTE (Henry): limitar la espera (p. ej. 30 s) y reiniciar el contador al reasociar; evidencia: commit y log serie de un corte largo con reconexión. --> | [`config.example.h`](../include/config.example.h#L104), [`failedAttempt()`](../src/AwsIoTManager.cpp#L232-L242) | Henry | ⬜ |
| O3 | Servo SG90 alimentado desde 3V3: *brownout* probable (F1). | No se puede comprobar en el repositorio. <!-- PENDIENTE (grupo): confirmar fuente de 5 V propia, masa común y capacitor junto al servo; evidencia: foto del montaje en docs/evidencias/montaje/, circuito en docs/diagrams/proyecto-final/03-circuito y medición de tensión durante el movimiento. --> | — | Grupo (montaje) | ⬜ |
| O4 | Permisos amplios en la consola: `iot:*` sobre `*`, `AWSIoTFullAccess`, `AmazonDynamoDBFullAccess`. | Las plantillas versionadas ya son de mínimo privilegio, sin `iot:*` ni políticas administradas ([`aws-iot-policy.example.json`](aws-iot-policy.example.json), [`processor-execution-policy.example.json`](../aws/history/processor-execution-policy.example.json), [`alexa-execution-policy.example.json`](../lambda/iam/alexa-execution-policy.example.json)). Falta comprobar que sean las que están aplicadas. <!-- PENDIENTE (Henry): exportar las políticas aplicadas en la consola (sin ID de cuenta) y quitar las administradas; agregar la plantilla de solo lectura del acceso a datos de los reportes (dynamodb:DescribeTable y dynamodb:Query sobre SmartParkHistory). --> | Plantillas enlazadas | Henry | ⬜ |
| O5 | El firmware no imprime `esp_reset_reason()` ni el heap. | Sin cambios: no aparecen en `src/` ni en `include/`. <!-- PENDIENTE (Henry): imprimir la causa de reinicio en setup() y ESP.getFreeHeap() / ESP.getMinFreeHeap() en STATUS; evidencia: commit y log serie de PNF-01. --> | [`setup()`](../src/main.cpp#L128-L141), [`printStatus()`](../src/AwsIoTManager.cpp#L115-L139) | Henry | ⬜ |
| O6 | Las aperturas rechazadas por E2 no llegan al histórico. | Sin cambios: no existe `order_rejected` en el firmware ni en `validate_event()`. <!-- PENDIENTE (Henry): publicar order_rejected (bloqueada o vencida) y aceptarlo en validate_event(); evidencia: commit, prueba en lambda/tests/ e ítem en DynamoDB. --> | [`validate_event()`](../lambda/history_lambda_function.py#L87-L108) | Henry | ⬜ |
| O7 | Una sola sesión de pruebas, sin log serie ni exportación de CloudWatch. | Evidencia esperada: al menos dos sesiones, con el log serie completo de cada una y la exportación de CloudWatch de `SmartParkHistoryProcessor` y de la Lambda de la skill en `docs/evidencias/`. <!-- PENDIENTE (Isabella): sesión de pruebas. --> | — | Isabella | ⬜ |
| O8 | Estabilidad medida 10 min (no 15). | Evidencia esperada: log serie de ≥ 30 min continuos con el sistema completo (RNF1), con `STATUS` al inicio y al final y los eventos del periodo en DynamoDB y en Power BI. <!-- PENDIENTE (Isabella): PNF-01. --> | — | Isabella | ⬜ |
| O9 | Respuesta por voz cronometrada en segundos enteros; cortes de red en minutos. | Evidencia esperada: video ≥ 30 fps con el simulador y el servo en el mismo cuadro, tiempos en décimas, ≥ 10 repeticiones con media y máximo (RNF4); cortes medidos con el log serie (RNF6). <!-- PENDIENTE (Isabella): PF-02 y PF-06. --> | — | Isabella | ⬜ |
| O10 | 7 de 40 transiciones IR; latencia de almacenamiento (Δ1) sin medir. | Evidencia esperada: 40 transiciones IR cruzadas por `eventId` con la exportación de DynamoDB (RNF3), y la latencia de almacenamiento a partir de los atributos de los ítems y de CloudWatch (RNF8). <!-- PENDIENTE (Isabella): PF-03 y PF-04. --> | — | Isabella | ⬜ |
| O11 | RNF10, E2, E3, E4 y PF-03 solo con pruebas automáticas. | Evidencia esperada: prueba en vivo con el objeto físico de E1–E6 sin red, de E4 con una orden vencida y de la vinculación (PF-03), con video y log serie. <!-- PENDIENTE (Isabella): PF-01, PF-03 y PF-06. --> | — | Isabella | ⬜ |
| O12 | Ninguna falla se volvió a medir tras identificar su causa. | Evidencia esperada: cada ficha de 4.4 con diagnóstico, corrección (commit) y nueva medición. <!-- PENDIENTE (equipo): depende de los resultados de la sesión de pruebas. --> | [4.4](#44-análisis-de-fallas-correcciones-y-nueva-medición) | Equipo | ⬜ |
| O13 | Endpoint real de AWS IoT en la plantilla de configuración. | Sin cambios: la plantilla todavía tiene el endpoint real. <!-- PENDIENTE (Henry): reemplazarlo por xxxxxxxxxxxxxx-ats.iot.us-east-1.amazonaws.com; evidencia: commit. El endpoint sigue en el historial de git; no es una credencial (el acceso exige el certificado X.509). --> | [`config.example.h`](../include/config.example.h#L16) | Henry | ⬜ |
| O14 | Trabajo desigual y commits en ráfaga. | Cada integrante hace commits con su propia cuenta y en pasos pequeños durante el proyecto. <!-- PENDIENTE (Carlos, Sesión 6): resumen de commits por autor y por fecha con git shortlog -sn y git log --format="%an %ad". --> | Historial de commits del repositorio | Equipo | ⬜ |
| A1 | §5.5 #5 y §7.1: el firmware no registra la hora ni el `eventId` de cada publicación del histórico. | Imprimir en el log serie `epoch_ms` y `eventId` de cada publicación. Habilita RNF7 (cruce uno a uno con DynamoDB) y RNF8 (latencia desde la publicación). <!-- PENDIENTE (Henry), prioridad alta: cargado en el ESP32 antes de la sesión de pruebas de Isabella (miércoles 9-Dic); evidencia: commit y log serie con los eventId publicados. --> | [`HistoryPublisher::publish()`](../src/HistoryPublisher.cpp#L135-L158) | Henry | ⬜ |
| A2 | §7.1: TTL (`expiresAt`, 13 meses) en `SmartParkHistory`. | No se aplicó. Con un solo Thing, unos pocos miles de ítems y almacenamiento dentro de la capa gratuita (25 GB), la retención no influye en ningún RF ni en el costo (RNF11). Queda como recomendación para un uso real (8). | [`table.example.json`](../aws/history/table.example.json) | — | No atendida — justificada |
| A3 | §7.1: GSI `eventType` + `eventKey` para paneles de varios Things. | No se aplicó. Todos los reportes consultan un Thing con `Query` sobre la clave primaria `thingName` + `eventKey` (RF18). El índice solo sirve para paneles de varios parqueos, que este caso no tiene (1.2). | [`table.example.json`](../aws/history/table.example.json), [`export_history.py`](../reports/powerbi/export_history.py#L74-L90) | — | No atendida — justificada |
| A4 | §7.1: la respuesta de voz no explica un bloqueo (`reported.ultima_orden`). | Ligada a O1: mismo cambio y mismo despliegue de la Lambda de la skill. Con la E3 modificada, un cierre por voz se bloquea si hay algo en la entrada, y hoy Alexa no lo explica. <!-- PENDIENTE (Henry): leer reported.ultima_orden tras la orden y explicar "bloqueada" o "vencida". Si O1 no se hace, en la Sesión 6 pasa a "No atendida — justificada" y en la demo se explica de palabra el bloqueo de E3. --> | [`barrier_handlers.py`](../lambda/handlers/barrier_handlers.py) | Henry | ⬜ |

**Resumen:** 0 atendidas · 2 no atendidas y justificadas · 16 pendientes.

## 7. Conclusiones

<!-- PENDIENTE: conclusiones fundamentadas en los resultados medidos. Responsable: Carlos (Sesión 5). -->

## 8. Recomendaciones

<!-- PENDIENTE: recomendaciones técnicas hacia un uso real. Responsable: Carlos (Sesión 5). -->

## 9. Anexos

### 9.1 Glosario

<!-- PENDIENTE: términos técnicos usados en el informe. Responsable: Carlos (Sesión 5). -->

### 9.2 Referencias

<!-- PENDIENTE: documentación oficial citada (AWS, Alexa, WiFiManager, Power BI). Responsable: Carlos (Sesión 5). -->

### 9.3 Evidencias de las pruebas

<!-- PENDIENTE: índice de docs/evidencias/ (logs serie, CloudWatch, DynamoDB, fotos, videos). Responsable: Isabella + Carlos (Sesión 4). -->

### 9.4 Configuraciones exportadas

<!-- PENDIENTE: enlaces a política de IoT, reglas, roles IAM, tablas, modelo de la skill, acceso a datos y plantilla de configuración (sin secretos). Responsable: Henry + Carlos (Sesión 3). -->

### 9.5 Diagramas

<!-- PENDIENTE: índice de docs/diagrams/proyecto-final/ (y de los diagramas de la P4 que no cambian) con fuente e imagen. Responsable: Carlos (Sesión 2). -->

### 9.6 Reportes

<!-- PENDIENTE: enlaces a SmartPark_Reportes.pbix, el PDF exportado y las capturas con datos reales. Responsable: Isabella + Carlos (Sesión 5). -->
