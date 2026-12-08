# Modelo de Datos y Tablas de Power BI — SmartPark (Entrega Final · RF17 / RF18)

**Enfoque:** Arquitectura analítica (Esquema Estrella) y catálogo de tablas visuales prioritarias para la toma de decisiones sobre datos reales de `SmartParkHistory` (DynamoDB).  
**Fuente de entrada:** CSVs normalizados y `resumen.json` generados por [`export_history.py`](export_history.py) (contrato en [`diccionario.md`](diccionario.md)).  
**Código complementario listo para copiar en Power BI Desktop:**
- Transformaciones de ingesta (Power Query M): [`powerquery-transformaciones.pq`](powerquery-transformaciones.pq)
- Tablas derivadas y medidas DAX: [`dax-modelo-smartpark.dax`](dax-modelo-smartpark.dax)

---

## 1. Diagnóstico Senior del Dataset Actual (Auditoría de Evidencia Real)

Antes de construir visuales, se perfiló el conjunto histórico real actualmente versionado en el repositorio (`PF-04`: `historial-barrera.csv` + `historial-muestra.csv`, depurado con las mismas reglas de `export_history.py`).

| Dimensión auditada | Valor observado en muestra actual | Impacto analítico en Power BI |
| --- | --- | --- |
| Filas leídas / limpias | 88 leídas → **84 eventos únicos** (2 duplicados, 2 pruebas `prueba-*` excluidas) | El ETL ya garantiza unicidad por `(thingName, eventId)`. |
| Cobertura temporal (Bolivia, UTC−4) | `2026-11-19 16:32:28` a `2026-11-22 23:33:41` (no continua) | Obliga a calcular duraciones **solo dentro del mismo `bootId`** y con tope de brecha (`≤ 10 min`), nunca entre días sin cobertura. |
| Dispositivos (`thingName`) | 1 (`smartpark-grupo9-01`) | El filtro obligatorio por *Thing* (RF17) queda parametrizado vía `DimDispositivo` para escalar a N parqueos. |
| Distribución por tipo | `occupancy_changed`: 38 · `barrier_changed`: 38 · `sample`: 8 | Las 3 tablas de hechos se alimentan; `eventos` consolida el 100 %. |
| Plazas y capacidad observadas | **Solo plaza 1**, `capacidad = 1` en las 46 lecturas (`ocupacion` + `muestras`) | Las plazas 2, 3 y 4 aparecen sin cobertura en esta captura inicial. Al ejecutar la prueba final con 4 plazas y actualizar los CSV, el modelo las llena automáticamente sin tocar fórmulas. |
| Modos de operación observados | **100 % `manual`** (0 registros en `automatico`) | En esta muestra `Minutos Bloqueo Activo = 0`. La corrida final de ≥ 30 min debe incluir operación en `automatico` (y parqueo lleno) para poblar M3. |
| Orígenes de barrera (`barrier_changed`) | `legado`: 31 (16 aperturas, 15 cierres) · `edge`: 7 (3 aperturas, 4 cierres) · `voz`: 0 · `nube`: 0 | Las órdenes actuales de Alexa llegan en formato V1 (`desired.barrera`) y se registran como `legado`. `DimOrigen` traduce esto claramente al usuario de negocio. |
| Estancias completadas (M4) | **17 pares `libre → ocupado → libre`** en plaza 1 (mediana 1,06 s; media 5,07 s; P95 14,64 s; máx 52,37 s) | Son pruebas rápidas de banco; el emparejamiento funciona y escala directo a minutos/horas en uso real. |
| Ciclos de barrera (`abierta → cerrada`) | **17 ciclos completos** (total 14,69 min abierta; media 51,8 s; `edge` 2,5 s vs `legado` 58,4 s) | Permite responder directamente al indicador de **tiempo de funcionamiento del actuador** pedido en RF17. |
| Latencia de llegada `Δ0 = receivedAt − occurredAt` | Aislados (37): mediana 1,2 s, máx 9,8 s · En cola (47): mediana 53,4 s, máx 179,1 s | Excelente indicador de desempeño IoT para explicar la política de 1 publicación / 10 s durante ráfagas. |

> **Recomendación crítica previa a la demo:** Ejecutar una corrida física continua ≥ 30 min con las **4 plazas activas (`capacidad = 4`)**, transiciones en **las 4 plazas**, cambios entre **`manual` y `automatico`**, al menos un episodio de **parqueo lleno en `automatico`**, y movimientos de barrera tanto por **Alexa (`legado`)** como por **control local / barrera automática (`edge`)**. Luego re-exportar con `export_history.py` y pulsar **Actualizar** en Power BI.

---

## 2. Arquitectura de Tablas en Power BI (Esquema Estrella)

Para cumplir **RF17** (filtrado simultáneo por *Thing* y rango de fechas en todas las visualizaciones) sin relaciones muchos-a-muchos ni filtros ambiguos, el modelo en Power BI Desktop se divide en **4 capas de tablas**:

```mermaid
erDiagram
    DimDispositivo ||--o{ eventos : "thingName"
    DimDispositivo ||--o{ ocupacion : "thingName"
    DimDispositivo ||--o{ barrera : "thingName"
    DimDispositivo ||--o{ muestras : "thingName"
    DimDispositivo ||--o{ FactEstadoParqueo : "thingName"
    DimDispositivo ||--o{ FactOcupacionPlaza : "thingName"
    DimDispositivo ||--o{ FactEstancias : "thingName"
    DimDispositivo ||--o{ FactCiclosBarrera : "thingName"

    DimCalendario ||--o{ eventos : "Fecha"
    DimCalendario ||--o{ ocupacion : "Fecha"
    DimCalendario ||--o{ barrera : "Fecha"
    DimCalendario ||--o{ muestras : "Fecha"
    DimCalendario ||--o{ FactEstadoParqueo : "Fecha"
    DimCalendario ||--o{ FactOcupacionPlaza : "Fecha"
    DimCalendario ||--o{ FactEstancias : "FechaEntrada"
    DimCalendario ||--o{ FactCiclosBarrera : "FechaApertura"

    DimHora ||--o{ eventos : "Hora"
    DimHora ||--o{ FactEstadoParqueo : "Hora"
    DimHora ||--o{ FactOcupacionPlaza : "Hora"
    DimHora ||--o{ barrera : "Hora"

    DimPlaza ||--o{ ocupacion : "slot"
    DimPlaza ||--o{ FactOcupacionPlaza : "Plaza"
    DimPlaza ||--o{ FactEstancias : "Plaza"

    DimOrigen ||--o{ eventos : "origin"
    DimOrigen ||--o{ barrera : "origin"
    DimOrigen ||--o{ FactCiclosBarrera : "OrigenApertura"
```

### 2.1 Inventario completo de tablas del modelo

| Capa | Tabla en Power BI | Origen | Granularidad (1 fila = …) | Propósito principal |
| --- | --- | --- | --- | --- |
| **Dimensión** | `DimDispositivo` | DAX (`DISTINCT`) | 1 dispositivo (`thingName`) | Segmentador obligatorio de *Thing* (RF17). |
| **Dimensión** | `DimCalendario` | DAX (`CALENDAR`) | 1 día calendario (hora Bolivia) | Segmentador obligatorio de rango de fechas (RF17) y agregaciones diarias. |
| **Dimensión** | `DimHora` | DAX (`GENERATESERIES`) | 1 franja horaria (`00:00` a `23:00`) | Columnas de la matriz de calor horaria (M1) y análisis de horas pico. |
| **Dimensión** | `DimPlaza` | DAX (`DATATABLE`) | 1 plaza física (`1` a `4`) | Filas de M1 y M4; garantiza ver las 4 plazas incluso si alguna tiene 0 eventos. |
| **Dimensión** | `DimOrigen` | DAX (`DATATABLE`) | 1 origen (`legado`, `voz`, `edge`, `nube`) | Traduce códigos técnicos a etiquetas ejecutivas claras (M2). |
| **Hecho base** | `eventos` | CSV (`eventos.csv`) | 1 evento validado de DynamoDB | Conteo global, distribución por tipo/origen, latencia `Δ0` e integridad `bootId/seq`. |
| **Hecho base** | `ocupacion` | CSV (`ocupacion.csv`) | 1 evento `occupancy_changed` | Transiciones discretas por plaza (`libre ↔ ocupado`) y estado de entrada. |
| **Hecho base** | `barrera` | CSV (`barrera.csv`) | 1 evento `barrier_changed` | Aperturas y cierres estimados de la barrera por origen (M2). |
| **Hecho base** | `muestras` | CSV (`muestras.csv`) | 1 evento `sample` (cada 300 s) | Control de cobertura temporal, verificación de intervalos de 300 s y telemetría HC-SR04. |
| **Hecho analítico** | `FactEstadoParqueo` | DAX (`UNION` + intervalo) | 1 tramo entre 2 instantáneas del mismo `bootId` | Tiempo observado válido, minutos lleno y minutos con bloqueo automático (M3). |
| **Hecho analítico** | `FactOcupacionPlaza` | DAX (despivoteo 4 plazas) | 1 tramo × 1 plaza reportada (`1..4`) | Base exacta para el % de tiempo ocupado por plaza y franja horaria (M1). |
| **Hecho analítico** | `FactEstancias` | DAX (pares entrada/salida) | 1 estancia completa `libre→ocupado→libre` | Permanencia media, mediana, P95, rotación y tabla de últimas estancias (M4). |
| **Hecho analítico** | `FactCiclosBarrera` | DAX (pares apertura/cierre) | 1 ciclo `abierta → cerrada` mismo `bootId` | Tiempo de funcionamiento/apertura del actuador SG90 por origen (RF17 + M2). |
| **Control / Meta** | `ControlETL` | JSON (`resumen.json`) | 1 ejecución de exportación | Auditoría de vigencia de datos, cobertura y descartes del ETL (RF18). |
| **Contenedor** | `_Medidas` | DAX (tabla vacía) | — | Agrupa todas las medidas KPI en carpetas ordenadas por página. |

> **Regla de oro de modelado:** Todas las relaciones son **1 a muchos (`1:*`)** con **dirección de filtro única** (de Dimensión hacia Hecho). **Nunca** relacionar `eventos`, `ocupacion`, `barrera` y `muestras` entre sí para evitar ciclos o filtros cruzados erróneos.

---

## 3. Tablas Visuales de Power BI — Lo Más Relevante a Mostrar

Cada página del informe debe incluir en la franja superior los **2 segmentadores globales sincronizados** (RF17):
1. **Dispositivo (`DimDispositivo[thingName]`)** — lista desplegable.
2. **Rango de fechas (`DimCalendario[Fecha]`)** — selector *Entre* (fecha inicio → fecha fin).

A continuación se definen las **tablas y matrices más relevantes** que un analista senior presentaría para la defensa y la toma de decisiones, con **los valores reales actuales** para validar inmediatamente los cálculos en Power BI Desktop.

---

### Página 1 · Resumen Ejecutivo y Control Operativo

**Decisión que apoya:** Conocer en 10 segundos el estado global de uso del parqueo, el canal predominante de operación y si los datos del reporte están vigentes y completos antes de tomar decisiones.

#### Tabla 1.1 — Resumen Diario de Operación (Visual: *Tabla*)
- **Filas:** `DimCalendario[Fecha]` (orden descendente).
- **Columnas más relevantes:**

| Fecha | Eventos Totales | Transiciones Plaza | Aperturas Barrera | Cierres Barrera | Muestras (300 s) | % Origen Alexa/Legado | Latencia Mediana `Δ0` (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2026-11-22 | 31 | 0 | 16 | 15 | 0 | 87,1 % | 2,7 |
| 2026-11-20 | 10 | 5 | 2 | 3 | 0 | 40,0 % | 2,0 |
| 2026-11-19 | 43 | 33 | 1 | 1 | 8 | 0,0 % | 69,0 |
| **Total / Global** | **84** | **38** | **19** | **19** | **8** | **36,9 %** | **9,7** |

- **Formato condicional recomendado:** Barra de datos en *Aperturas Barrera*; ícono de alerta en *Latencia Mediana `Δ0`* (verde `≤ 15 s`, ámbar `15–60 s`, rojo `> 60 s`).

#### Tabla 1.2 — Vigencia y Auditoría del Conjunto de Datos (Visual: *Tabla* · fuente `ControlETL` / `resumen.json`, RF18)
- **Propósito:** Demostrar en vivo durante la defensa cuándo se actualizó el reporte, de qué fuente provino y cuántos registros se limpiaron sin pérdida silenciosa.

| Fuente | Última Exportación (UTC) | Primer Evento Local | Último Evento Local | Filas Leídas | Filas Limpias | Duplicados | Pruebas Excluidas | Inválidos |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| `evidence_csv` / `dynamodb` | *(de `resumen.json`)* | 2026-11-19 16:32 | 2026-11-22 23:33 | 88 | 84 | 2 | 2 | 0 |

---

### Página 2 · M1 — Ocupación por Plaza y Franja Horaria

**Decisión que apoya:** Identificar horas pico y desequilibrio de uso entre plazas para definir horarios de mayor demanda, tarifas diferenciadas o mantenimiento preventivo del sensor IR.

#### Tabla 2.1 — Matriz de Calor de Ocupación `Plaza × Franja Horaria` (Visual: *Matriz*)
- **Filas:** `DimPlaza[NombrePlaza]` (`Plaza 1`, `Plaza 2`, `Plaza 3`, `Plaza 4` — activar *"Mostrar elementos sin datos"* para hacer explícitas las plazas sin cobertura).
- **Columnas:** `DimHora[Franja]` (`00 h` .. `23 h` o filtrada a horario operativo).
- **Valores:** `[% Ocupación Plaza]` (tiempo en estado `ocupado` ÷ tiempo observado con estado conocido `libre` o `ocupado`).
- **Formato condicional de fondo (escala de color):**
  - `< 20 %`: azul muy claro (`#EAF2FF`)
  - `20 % – 59 %`: azul medio (`#93C5FD`)
  - `60 % – 79 %`: azul intenso (`#3B82F6`)
  - `≥ 80 %`: azul oscuro (`#1D4ED8`) con texto blanco
  - Sin cobertura (`BLANK`): gris claro (`#F1F5F9`)

#### Tabla 2.2 — Desempeño Consolidado por Plaza (Visual: *Tabla*)
Complementa la matriz de calor con volumen de actividad y cobertura real por sensor IR:

| Plaza | Transiciones (`occupancy_changed`) | Entradas (`libre→ocupado`) | Salidas (`ocupado→libre`) | Tiempo Observado (min) | Tiempo Ocupado (min) | % Ocupación | Cobertura (sin `desconocido`) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Plaza 1 | 38 | 20 | 18 | 14,29 | 12,74 | 89,1 % | 100,0 % |
| Plaza 2 | 0 | 0 | 0 | — | — | Sin datos | 0,0 % |
| Plaza 3 | 0 | 0 | 0 | — | — | Sin datos | 0,0 % |
| Plaza 4 | 0 | 0 | 0 | — | — | Sin datos | 0,0 % |

*(En esta captura PF-04 solo estuvo configurada la plaza 1 con `capacidad = 1`; con la corrida final de 4 plazas la tabla se completa para las 4 filas automáticamente.)*

---

### Página 3 · M2 — Actividad y Tiempo de Funcionamiento de la Barrera

**Decisión que apoya:** Evaluar cuánto se usa el control por voz (Alexa) frente al control local/automático (Edge), detectar desgaste mecánico del actuador (servo SG90) y medir cuánto tiempo permanece abierta la barrera (RF17: *tiempo de funcionamiento de un actuador*).

#### Tabla 3.1 — Movimientos de Barrera por Día y Origen (Visual: *Matriz*)
- **Filas:** `DimCalendario[Fecha]`
- **Columnas:** `DimOrigen[EtiquetaNegocio]`
- **Valores:** `[Aperturas Barrera]` (y opcionalmente `[Cierres Barrera]` / `[% Participación Aperturas]`).

| Fecha | Alexa · Voz V1 (`legado`) | Edge · Local/Auto (`edge`) | Alexa · Voz V2 (`voz`) | Nube (`nube`) | Total Aperturas | Total Cierres |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2026-11-19 | 0 | 1 | 0 | 0 | **1** | **1** |
| 2026-11-20 | 2 | 0 | 0 | 0 | **2** | **3** |
| 2026-11-22 | 14 | 2 | 0 | 0 | **16** | **15** |
| **Total** | **16 (84,2 %)** | **3 (15,8 %)** | **0 (0,0 %)** | **0 (0,0 %)** | **19** | **19** |

#### Tabla 3.2 — Tiempo de Funcionamiento / Apertura del Actuador por Origen (Visual: *Tabla* · fuente `FactCiclosBarrera`)
- **Por qué es clave para un Analista Senior:** Contar aperturas no basta; si una barrera queda abierta 6 minutos por voz frente a 2,5 segundos en local/automático, existe un riesgo de seguridad o ingreso sin control.

| Origen de Apertura | Ciclos Completos (`abierta→cerrada`) | Tiempo Total Abierta (min) | Duración Media (s) | Mediana (s) | Mín (s) | Máx (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Alexa · Voz V1 (`legado`) | 15 | 14,60 | 58,4 | 19,0 | 6,9 | 378,9 |
| Edge · Local/Auto (`edge`) | 2 | 0,09 | 2,5 | 2,5 | 1,9 | 3,1 |
| **Total** | **17** | **14,69** | **51,8** | **13,6** | **1,9** | **378,9** |

> **Nota de negocio para la defensa:** Con la incorporación del cierre automático en modo `automatico` (`AutomaticBarrier`, commit `e7be530`), esta tabla permitirá comparar la reducción directa del tiempo que la barrera permanece abierta entre `manual` y `automatico`.

---

### Página 4 · M3 — Saturación, Bloqueo Automático y Demanda en Entrada

**Decisión que apoya:** Determinar si la capacidad del parqueo es insuficiente, cuánto tiempo operó el bloqueo automático en el Edge (regla E2) y si se acumulan vehículos esperando frente a la barrera (HC-SR04) cuando el parqueo está lleno.

#### Tabla 4.1 — Saturación y Bloqueo por Día (Visual: *Tabla* · fuente `FactEstadoParqueo`)

| Fecha | Tiempo Observado (min) | Tiempo Parqueo Lleno (min) | % Tiempo Lleno | Tiempo Bloqueo Activo (min) | Episodios de Lleno | Obs. Vehículo en Entrada con Parqueo Lleno |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2026-11-19 | 14,16 | 12,68 | 89,6 % | 0,00 | 18 | 21 |
| 2026-11-20 | 0,13 | 0,06 | 46,2 % | 0,00 | 3 | 0 |
| **Total** | **14,29** | **12,74** | **89,1 %** | **0,00** | **21** | **21** |

- **Definiciones exactas (coherentes con `consultas.txt` y M3):**
  - **Lleno:** `disponibles = 0` y `ocupados = capacidad`.
  - **Bloqueo Activo:** `Lleno = TRUE` y `modo = "automatico"`.
  - **Episodio de lleno:** transición de `ocupacion` donde `disponibles = 0` y `ocupados = capacidad` (el parqueo pasó a llenarse).
  - **Vehículo en entrada con parqueo lleno:** observación donde `Lleno = TRUE` y `vehiculo_detectado = TRUE` (proxy real de **demanda insatisfecha en puerta** usando el HC-SR04!).
  - **Transparencia sobre *Aperturas rechazadas*:** Se muestra tarjeta KPI informativa `N/D (requiere evento order_rejected)` porque el contrato `v1` actual registra el rechazo solo en `Shadow.reported.ultima_orden` y no como evento en `SmartParkHistory`.

#### Tabla 4.2 — Telemetría del Sensor de Entrada HC-SR04 (Visual: *Tabla* · fuente `FactEstadoParqueo`)
Aprovecha el sensor ultrasónico para aportar valor analítico de acceso y detección de lecturas fuera de rango:

| Fecha | Lecturas Válidas HC-SR04 | Distancia Mín (cm) | Distancia Mediana (cm) | Distancia Promedio (cm) | Distancia Máx (cm) | % Obs. con Vehículo (`≤ 15 cm`) | Lecturas Ausentes / Fuera de Rango |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2026-11-19 | 41 | 4,6 | 5,2 | 11,8 | 56,9 | 90,2 % (37) | 0 |
| 2026-11-20 | 5 | 44,6 | 45,6 | 45,4 | 45,6 | 0,0 % (0) | 0 |
| **Total** | **46** | **4,6** | **5,2** | **15,5** | **56,9** | **80,4 % (37)** | **0** |

---

### Página 5 · M4 — Tiempo de Permanencia y Rotación por Plaza

**Decisión que apoya:** Definir tiempos máximos de estadía, estructura de tarifas por tramo y eficiencia de rotación del parqueo.

#### Tabla 5.1 — Estadísticas de Permanencia y Rotación por Plaza (Visual: *Tabla* · fuente `FactEstancias`)

| Plaza | Estancias Completas | Permanencia Media | Mediana | Percentil 95 (P95) | Mín | Máx | Rotación (estancias / día activo) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Plaza 1 | 17 | 5,1 s (0,08 min) | 1,1 s | 14,6 s | 0,2 s | 52,4 s | 8,5 / día |
| Plaza 2 | 0 | — | — | — | — | — | — |
| Plaza 3 | 0 | — | — | — | — | — | — |
| Plaza 4 | 0 | — | — | — | — | — | — |

> **Nota de formato inteligente en Power BI:** En las pruebas de banco las estancias duran segundos; en operación real duran minutos. Usar la medida `[Permanencia Media (min)]` para el informe final (como el mockup M4) y mostrar en el tooltip o columna auxiliar los segundos (`[Permanencia Media (seg)]`) para que las pruebas cortas no se redondeen visualmente a `0 min`.

#### Tabla 5.2 — Distribución por Tramo de Permanencia (Visual: *Tabla* · fuente `FactEstancias`)
- **Filas:** `FactEstancias[RangoPermanencia]` (`< 15 min`, `15–30 min`, `30–60 min`, `60–120 min`, `> 120 min`).
- **Columnas:** `Estancias`, `% del Total`, `Tiempo Acumulado (min)`.

#### Tabla 5.3 — Últimas Estancias Registradas (Visual: *Tabla* · ordenada por `SalidaLocal DESC`, Top 15)
Réplica exacta de la tabla de detalle del mockup M4:

| Plaza | Dispositivo | Sesión (`bootId`) | Entrada (Hora Bolivia) | Salida (Hora Bolivia) | Duración (seg) | Duración (min) | Tramo |
| :---: | --- | --- | --- | --- | ---: | ---: | --- |
| 1 | `smartpark-grupo9-01` | `df03561b` | 2026-11-20 00:56:20 | 2026-11-20 00:56:22 | 2,0 | 0,03 | `< 15 min` |
| 1 | `smartpark-grupo9-01` | `df03561b` | 2026-11-20 00:56:18 | 2026-11-20 00:56:19 | 0,2 | 0,00 | `< 15 min` |
| 1 | `smartpark-grupo9-01` | `39cdb54e` | 2026-11-19 16:59:53 | 2026-11-19 16:59:56 | 2,3 | 0,04 | `< 15 min` |
| 1 | `smartpark-grupo9-01` | `39cdb54e` | 2026-11-19 16:59:31 | 2026-11-19 16:59:34 | 2,9 | 0,05 | `< 15 min` |
| 1 | `smartpark-grupo9-01` | `39cdb54e` | 2026-11-19 16:58:52 | 2026-11-19 16:59:07 | 14,6 | 0,24 | `< 15 min` |

---

### Página 6 · Calidad de Datos, Integridad y Desempeño IoT (Soporte RNF y Defensa)

**Decisión que apoya:** Verificar la confiabilidad técnica del sistema IoT (estabilidad sin reinicios, integridad de entrega por secuencia `seq`, cumplimiento de latencia `Δ0 ≤ 15 s` y regularidad de muestras cada 300 s — exigido en `Proyecto_final.md` §2.2).

#### Tabla 6.1 — Integridad y Latencia por Sesión de Arranque (`bootId`) (Visual: *Tabla* · fuente `eventos`)
Permite detectar reinicios inesperados y medir integridad por identificador `seq` directamente desde Power BI:

| Sesión (`bootId`) | Inicio Local | Fin Local | Duración Sesión (min) | Eventos Recibidos (`M`) | Seq Mín | Seq Máx | Secuencias Esperadas (`N`) | Integridad (`M / N`) | Latencia Media `Δ0` (s) | Latencia Máx `Δ0` (s) |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `58ffafe8` | 19/11 16:32 | 19/11 16:32 | 0,0 | 1 | 1 | 1 | 1 | 100,0 % | 2,5 | 2,5 |
| `39cdb54e` | 19/11 16:45 | 19/11 17:00 | 14,9 | 38 | 1 | 50 | 50 | 76,0 % | 84,8 | 179,1 |
| `df03561b` | 20/11 00:56 | 20/11 00:56 | 0,1 | 5 | 2 | 6 | 6 | 83,3 % | 18,9 | 34,3 |
| *(+ sesiones solo barrera del 20 y 22 nov)* | … | … | … | 40 | — | — | *(export. parcial)* | — | 5,1 | 21,8 |

> **Valor diferencial en la defensa:** Si el docente pregunta *"¿cómo saben si se perdieron mensajes o si el ESP32 se reinició durante la prueba de 30 minutos?"*, esta tabla muestra un único `bootId` continuo, `Duración ≥ 30 min` e `Integridad = 100 %` con `M = N` sin huecos de secuencia.

#### Tabla 6.2 — Comparativa de Latencia `Δ0` (Aislados vs. En Cola) (Visual: *Tabla* · fuente `eventos`)
Explica el comportamiento esperado del límite del firmware (`HISTORY_PUBLISH_INTERVAL_MS = 10 s`):

| Condición de Envío | Eventos (`n`) | Mín (s) | Mediana (s) | Promedio (s) | P95 (s) | Máx (s) | Cumple `≤ 15 s` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Aislados (sin cola previa) | 37 | 0,2 | 1,2 | 2,2 | 9,6 | 9,8 | **37 / 37 (100 %)** |
| En cola (ráfaga < 10 s) | 47 | 1,3 | 53,4 | 73,2 | 173,7 | 179,1 | 10 / 47 (21,3 %) |
| **Total** | **84** | **0,2** | **9,7** | **42,0** | **171,8** | **179,1** | **47 / 84 (56,0 %)** |

---

## 4. Priorización: Qué Mostrar Si el Tiempo de Defensa es Corto (Top 6 Tablas Imprescindibles)

Si la demo tiene solo 20 minutos totales para todo el sistema (§4.1), estas **6 tablas** concentran el 100 % del puntaje de RF17/RF18:

1. **Tabla 1.1 (Resumen Diario)** + **Tabla 1.2 (Auditoría ETL)** → demuestra datos reales, cobertura y actualización automatizada (RF18).
2. **Tabla 2.1 (Matriz de Calor Plaza × Hora)** → responde M1 (*cuándo y dónde hay mayor demanda*).
3. **Tabla 3.1 (Barrera por Día y Origen)** + **Tabla 3.2 (Tiempo de Apertura del Actuador)** → responde M2 y el requerimiento explícito de RF17 sobre tiempo de funcionamiento del actuador y origen `voz`/`legado`/`edge`.
4. **Tabla 4.1 (Saturación, Bloqueo y Vehículos en Entrada)** → responde M3 (*cuándo el parqueo se satura y cuánto opera el bloqueo automático*).
5. **Tabla 5.1 + 5.3 (Permanencia por Plaza + Últimas Estancias)** → responde M4 (*rotación y tiempo de estadía*).
6. **Tabla 6.1 (Integridad por `bootId`/`seq` y Latencia `Δ0`)** → prueba irrefutable en Power BI de los RNF de estabilidad prolongada e integridad por identificador (§2.2).

---

## 5. Flujo Rápido de Construcción en Power BI Desktop

1. **Generar/actualizar CSVs** con `export_history.py` en una carpeta local fija (p. ej. `C:\SmartParkData\`), conservando los nombres `eventos.csv`, `ocupacion.csv`, `barrera.csv`, `muestras.csv` y `resumen.json`.
2. **Crear parámetro `RutaDatos`** en Power Query (`Administrar parámetros → Nuevo parámetro`, texto, ruta de la carpeta) para que cualquier integrante cambie la ruta en un solo lugar sin romper consultas.
3. **Pegar las 5 consultas M** de [`powerquery-transformaciones.pq`](powerquery-transformaciones.pq) en el Editor Avanzado (`eventos`, `ocupacion`, `barrera`, `muestras`, `ControlETL`). Esto garantiza:
   - Lectura UTF-8 con delimitador coma.
   - `distancia_cm` parseada con cultura `"en-US"` (punto decimal).
   - Preservación exacta de la hora local de Bolivia (`DateTimeZone.RemoveZone`) sin corrimiento de zona horaria.
   - Extracción lista de `bootId`, `seqNum`, `HoraLocal`, `LatenciaSeg` y clave compuesta `EventUID`.
4. **Cerrar y aplicar**.
5. **Crear las tablas DAX** y la tabla `_Medidas` copiando el archivo [`dax-modelo-smartpark.dax`](dax-modelo-smartpark.dax) desde **Herramientas de tabla → Nueva tabla / Nueva medida**.
6. **Configurar las relaciones** del diagrama Estrella (sección 2): todas `1:*`, dirección única, sin relaciones entre tablas de hechos. Marcar `DimCalendario` como **Tabla de fechas** (`Fecha`).
7. **Armar las 6 páginas** usando los visuales de Tabla y Matriz descritos en la sección 3 y sincronizar los dos segmentadores globales (`thingName` y `Fecha`) en todas las páginas.
8. **Seguridad (RF18):** El archivo `.pbix` nunca almacena claves AWS ni se conecta directamente a DynamoDB; solo consume la exportación de solo lectura producida con privilegio mínimo (`dynamodb:DescribeTable`, `dynamodb:Query`).
