# Hoja de registro — PF-08: reportes

RF17, RF18. Plan: [informe, 4.1](../../informe-proyecto-final.md#41-plan-de-pruebas). Se ejecuta después de PF-05 a PF-07. Guía del exportador: [README de Power BI](../../../reports/powerbi/README.md).

- Fecha: ____________  Responsables: ______________________________
- Perfil de AWS de solo lectura: ____________  Ventana exportada (desde / hasta): ____________
- Evidencia en `docs/evidencias/proyecto-final/PF-08/`: `resumen.json`, `captura-pagina-<n>.png` (6 páginas), `muestra-<eventos|ocupacion|barrera|muestras>.csv` (primeras 20 filas de cada CSV) y `put-item-denegado.txt` (salida del paso 5)

| # | Paso | Esperado | Observado | ¿Cumple? |
|---|---|---|---|---|
| 1 | `python export_history.py --profile <perfil> --thing smartpark-grupo9-01 --from <inicio> --to <fin>` | Termina sin error; `resumen.json` con conteos de la ventana |  |  |
| 2 | **Actualizar** en Power BI | Aparecen los eventos de PF-05 a PF-07 (origen `edge` de PF-06; órdenes por voz de PF-07) |  |  |
| 3 | Filtro por *Thing* (`DimDispositivo`) | Todas las páginas muestran solo `smartpark-grupo9-01` |  |  |
| 4 | Filtro por rango de fechas (`DimCalendario`) | Al elegir el día de la sesión, los indicadores cambian |  |  |
| 5 | Escritura con el perfil: `aws dynamodb put-item --table-name SmartParkHistory ... --profile <perfil>` | `AccessDeniedException` |  |  |

Observaciones: ______________________________________________________________
