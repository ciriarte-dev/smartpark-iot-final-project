# Diccionario de datos de SmartPark

Cada fila corresponde a un evento registrado. El identificador lógico para el ETL es `(thingName, eventId)`. En caso de duplicado se conserva el ejemplar con la recepción válida más temprana. `eventKey` permite rastrear el ítem original en DynamoDB. Los conteos de incidencias aparecen en `resumen.json`.

| Columnas comunes | Tipo en Power BI | Significado |
| --- | --- | --- |
| `thingName`, `eventId`, `eventKey` | Texto | Dispositivo, ID del evento y clave de ordenamiento original con los milisegundos de ocurrencia y el ID |
| `eventType` | Texto | `sample`, `occupancy_changed` o `barrier_changed` |
| `origin` | Texto | `edge`, `voz`, `nube` o `legado`. Un origen faltante queda vacío. |
| `schemaVersion` | Texto | Versión histórica `v1` |
| `occurredAt`, `receivedAt` | Entero de 64 bits | Milisegundos desde el epoch UTC del evento y de la recepción. La recepción puede quedar vacía. |
| `occurredAtUtc`, `receivedAtUtc` | Fecha/hora/zona | Las mismas marcas en formato ISO 8601 UTC |
| `occurredAtLocal`, `receivedAtLocal` | Fecha/hora/zona | Marcas ISO 8601 con el desplazamiento de la zona elegida. Por defecto, Bolivia. |
| `occurredDateLocal` | Fecha | Fecha de ocurrencia en la zona local, para agrupar conteos |

| CSV | Columnas de detalle | Tipo y significado |
| --- | --- | --- |
| `ocupacion` | `slot`, `estado_anterior`, `estado_actual` | Número de plaza y estados registrados. `estado_actual` se extrae de `data.slots[data.slot]`. |
| `ocupacion`, `muestras` | `slot_1` a `slot_4` | Texto. `libre`, `ocupado`, `desconocido` o vacío si no se informó la plaza. |
| `ocupacion`, `muestras` | `capacidad`, `ocupados`, `disponibles` | Enteros reportados. Una plaza desconocida queda fuera de los conteos de libres y ocupadas. |
| `ocupacion`, `muestras` | `modo`, `distancia_cm`, `vehiculo_detectado` | Texto `manual` o `automatico`, decimal en cm y booleano. Los valores inválidos o faltantes quedan vacíos. |
| `barrera` | `anterior`, `actual`, `posicion_estimada` | Estados de barrera y booleano. Una transición registra una posición estimada. El estado previo puede ser `desconocida`. |

Los campos `data.requestId` y el JSON completo quedan fuera del exportador. Solo se conservan los campos técnicos de la tabla y sus detalles enumerados aquí. Un valor vacío representa un dato ausente o inválido. El estado `desconocido` representa un valor reportado por el firmware.

La columna `capacidad` permite separar las configuraciones históricas de una y cuatro plazas sin cambiar los encabezados. `barrera` y `eventos` no exponen capacidad. `schemaVersion` describe el contrato del evento, no la versión del firmware. El resumen desglosa capacidades, tipos, orígenes y campos faltantes.
