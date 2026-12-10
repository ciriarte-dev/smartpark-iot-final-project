# SmartPark para Power BI · RF18

La entrega actual proviene de `results-3.csv`, una exportación local de DynamoDB. Contiene **1.003 eventos válidos** de un dispositivo y conserva sin cambios los 84 eventos de la primera entrega. Se leyeron 1.005 filas, se excluyeron dos eventos manuales (`prueba-slot1-001` y `prueba-mqtt-slot2-001`) y se encontraron cero duplicados. El deduplicador identifica eventos por `thingName` y `eventId` y conserva la primera recepción válida. El prefijo documentado `prueba` identifica las publicaciones manuales de este histórico. Una coincidencia con `test` no es un criterio de exclusión.

| Archivo | Anterior | Actual | Uso |
| --- | ---: | ---: | --- |
| `eventos.csv` | 84 | 1.003 | Actividad por fecha, dispositivo, tipo y origen |
| `ocupacion.csv` | 38 | 716 | 38 transiciones de una plaza y 678 de cuatro plazas |
| `barrera.csv` | 38 | 192 | 98 aperturas y 94 cierres estimados |
| `muestras.csv` | 8 | 95 | 8 muestras de una plaza y 87 de cuatro plazas |

La cobertura observada va del **19 de noviembre de 2026 a las 16:32:28.706 al 9 de diciembre a las 20:52:16.171**, hora de Bolivia. `receivedAt` y `occurredAt` conservan los milisegundos originales. `data/resumen.json` contiene fuente, hora de generación, criterios cuantificados y cobertura en UTC y Bolivia.

En la configuración de cuatro plazas se observan **205, 150, 172 y 151** transiciones en las plazas 1 a 4. El histórico adicional de una plaza aporta 38 a la plaza 1. Las transiciones y muestras incluyen 300 filas sin lectura válida de distancia ni presencia. Los CSV conservan estos campos vacíos.

## Actualizar desde el CSV de la consola

Desde la raíz del proyecto, ejecuta el ETL con la ruta local del archivo. El ejemplo escribe primero en una carpeta de revisión fuera de la ruta activa de Power BI.

```sh
python reports/powerbi/export_history.py --evidence "$HOME/Downloads/results-3.csv" --from 2026-01-01T00:00:00Z --to 2027-01-01T00:00:00Z --output /tmp/smartpark-powerbi-revision
python -m unittest discover -s reports/powerbi -v
```

Verifica el resumen y respalda los cinco archivos de `data/` antes de reemplazarlos con la exportación revisada.

## Actualizar desde DynamoDB

Usa Python 3.9 o superior y el perfil AWS local de solo lectura. En Windows puede hacer falta instalar `tzdata` con pip si Python carece de la base de zonas IANA. Ejecuta desde la raíz del repositorio y ajusta el nombre del perfil, el dispositivo y los límites del intervalo:

```sh
python -m pip install -r reports/powerbi/requirements.txt
python reports/powerbi/export_history.py --profile smartpark-lectura --thing smartpark-grupo9-01 --from '2026-11-19T00:00:00-04:00' --to '2026-12-06T23:59:59.999-04:00'
```

El script solo llama a `DescribeTable` y `Query` sobre `SmartParkHistory` en `us-east-1`. Usa `Scan` únicamente con `--allow-scan` cuando no se indica un dispositivo o las claves no admiten la consulta. Para una política de privilegio mínimo usa `dynamodb:DescribeTable` y `dynamodb:Query` sobre `arn:aws:dynamodb:us-east-1:<CUENTA>:table/SmartParkHistory`. Añade `dynamodb:Scan` al mismo recurso solo si necesitas ese modo. El IAM real y el esquema desplegado se podrán comprobar cuando esté configurado el perfil. [Consulta y paginación DynamoDB](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Query.KeyConditionExpressions.html)

Los límites se aplican a `occurredAt`, ambos inclusivos. El script reemplaza los cuatro CSV de la ventana solicitada al terminar de leer y preparar los datos. Usa una ventana acumulada si el informe necesita conservar el historial. Los filtros de dispositivo y período también se aplican a las evidencias. Para regenerar la entrega inicial:

```sh
python reports/powerbi/export_history.py --evidence docs/evidencias/pruebas/PF-04/historial-barrera.csv docs/evidencias/pruebas/PF-04/historial-muestra.csv --from 2026-01-01T00:00:00Z --to 2027-01-01T00:00:00Z
python -m unittest discover -s reports/powerbi -v
```

## Importar y actualizar en Power BI Desktop

1. Copia los cuatro CSV y `resumen.json` a una carpeta privada compartida. Conserva los nombres de archivo. El directorio `data/` excluye estos resultados de Git.
2. En Power BI Desktop selecciona **Obtener datos → Texto/CSV → Transformar datos** para cada archivo. Usa codificación UTF‑8 y delimitador **coma**. Define los identificadores como texto, los milisegundos como entero de 64 bits, la distancia como decimal con configuración regional inglesa para interpretar el punto y las marcas ISO como fecha/hora con zona. Usa `occurredDateLocal` como **Fecha** para los gráficos diarios. [Conector Texto/CSV de Microsoft](https://learn.microsoft.com/power-query/connectors/text-csv) · [Tipos en Power Query](https://learn.microsoft.com/en-us/power-query/data-types)
3. Usa `eventos.csv` para contar eventos totales. Las otras tablas contienen el detalle de esos mismos eventos. Para cruzarlas conserva `thingName` y `eventId` juntos como identidad, o crea una clave compuesta con ambos en Power Query.
4. Para los indicadores de la configuración actual, filtra `capacidad = 4` en `ocupacion` y `muestras` **antes** de construir las tablas de intervalos o permanencia. Puedes conservar las consultas completas como histórico. Los cuatro CSV mantienen sus encabezados y tipos.
5. Frecuencia propuesta para la entrega académica: **una actualización diaria y otra antes de cada demostración**. Tras una ejecución exitosa, tu compañera reemplaza los archivos en la misma ruta, revisa la cobertura en `resumen.json` y pulsa **Actualizar** en Power BI. La demora depende de la ejecución del exportador y de la actualización del informe.

## Indicadores y límites de las evidencias

| Mockup | Datos | Indicador y cobertura |
| --- | --- | --- |
| M1 · Ocupación por plaza y franja | `ocupacion` y `muestras` | Los cambios por plaza y las instantáneas son observables. El porcentaje de tiempo por plaza, la hora pico y la plaza más usada requieren intervalos con estado inicial y cobertura conocida. La exportación contiene cambios en las cuatro plazas. Para el informe actual usa solo la configuración con capacidad 4 y valida la continuidad de cada intervalo. |
| M2 · Aperturas por origen | `barrera` | Agrupa por `occurredDateLocal`, `actual` y `origin`. Las 98 aperturas incluyen 78 `edge` y 20 `legado`. Los 94 cierres incluyen 70 `edge` y 24 `legado`. Esta exportación no contiene movimientos `voz` ni `nube`. Cada apertura es un movimiento de barrera y por sí sola no mide entradas de vehículos. `legado` conserva origen no atribuido, y `edge` incluye movimientos locales sin distinguir Serial de automatización. |
| M3 · Saturación | `ocupacion` y `muestras` | Una observación de lleno requiere `disponibles = 0` y `ocupados = capacidad`. El modo permite identificar cuándo aplicaría el bloqueo en esa observación. Las horas semanales y episodios completos requieren continuidad. Las órdenes rechazadas quedan fuera porque el contrato no registra `order_rejected`. |
| M4 · Permanencia | `ocupacion` | Empareja `libre → ocupado` con el siguiente `ocupado → libre` del mismo dispositivo y plaza, dentro de cobertura validada. Excluye pares incompletos, estados desconocidos y cortes. Limita cualquier estimación a pares completos de la configuración analizada. Los extremos de exportación y las observaciones ausentes no acreditan cobertura continua. |

Consulta el [diccionario de datos](diccionario.md) para tipos, valores y campos opcionales.

`capacidad` distingue una plaza de cuatro en los eventos de observación. El esquema `v1` aparece en ambas configuraciones y no identifica una revisión de firmware ni distingue SmartPark V2 del Proyecto Final. Los eventos de barrera carecen de capacidad. Usa los intervalos de las pruebas documentadas si necesitas atribuir movimientos a una sesión concreta.
