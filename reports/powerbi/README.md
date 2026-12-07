# SmartPark para Power BI · RF18

El conjunto inicial proviene de dos exportaciones históricas de DynamoDB guardadas como evidencia PF‑04. Contiene 84 eventos de un dispositivo. La tabla remota no se pudo consultar en este entorno porque no había un perfil ni un proveedor de credenciales AWS disponible.

| Archivo | Filas | Uso |
| --- | ---: | --- |
| `eventos.csv` | 84 | Actividad por fecha, dispositivo, tipo y origen |
| `ocupacion.csv` | 38 | Transiciones registradas, todas en la plaza 1 |
| `barrera.csv` | 38 | 19 aperturas y 19 cierres estimados |
| `muestras.csv` | 8 | Instantáneas de las plazas y del sensor |

Se leyeron 88 filas de las capturas, se quitaron 2 duplicadas y se excluyeron 2 pruebas manuales identificadas por su prefijo `prueba`. La cobertura va del **19 de noviembre de 2026 a las 16:32:28.706 al 22 de noviembre a las 23:33:41.386**, hora de Bolivia. Los extremos describen el primer y último evento observados. No implican cobertura continua. `data/resumen.json` registra la fuente, la fecha UTC de exportación, el período solicitado y observado, y los conteos de cada ejecución.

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
4. Frecuencia propuesta para la entrega académica: **una actualización diaria y otra antes de cada demostración**. Tras una ejecución exitosa, tu compañera reemplaza los archivos en la misma ruta, revisa la cobertura en `resumen.json` y pulsa **Actualizar** en Power BI. La demora depende de la ejecución del exportador y de la actualización del informe.

## Indicadores y límites de las evidencias

| Mockup | Datos | Indicador y cobertura |
| --- | --- | --- |
| M1 · Ocupación por plaza y franja | `ocupacion` y `muestras` | Los cambios por plaza y las instantáneas son observables. El porcentaje de tiempo por plaza, la hora pico y la plaza más usada requieren intervalos con estado inicial y cobertura conocida. Estas capturas tienen transiciones solo de plaza 1 y ocho muestras. |
| M2 · Aperturas por origen | `barrera` | Agrupa por `occurredDateLocal`, `actual` y `origin`. Las 19 aperturas incluyen 16 `legado` y 3 `edge`. No hay movimientos `voz` ni `nube` en estas capturas. `legado` conserva origen no atribuido, y `edge` incluye movimientos locales sin distinguir Serial de automatización. |
| M3 · Saturación | `ocupacion` y `muestras` | Una observación de lleno requiere `disponibles = 0` y `ocupados = capacidad`. El modo permite identificar cuándo aplicaría el bloqueo en esa observación. Las horas semanales y episodios completos requieren continuidad. Las órdenes rechazadas quedan fuera porque el contrato no registra `order_rejected`. |
| M4 · Permanencia | `ocupacion` | Empareja `libre → ocupado` con el siguiente `ocupado → libre` del mismo dispositivo y plaza, dentro de cobertura validada. Excluye pares incompletos, estados desconocidos y cortes. La evidencia no permite estimar la permanencia o rotación de las cuatro plazas. |

Consulta el [diccionario de datos](diccionario.md) para tipos, valores y campos opcionales.
