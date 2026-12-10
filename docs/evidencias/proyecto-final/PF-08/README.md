# PF-08 — Reportes

**Requisitos:** RF17, RF18 · **Hoja de registro:** [pf-08-reportes.md](../../hojas-registro/pf-08-reportes.md) · **Informe:** [4.2](../../../informe-proyecto-final.md#42-pruebas-funcionales)

**Responsable:** Isabella (reporte: `80dd238`, `43d1933`, `1cfeca8`, `861d6a3`) y Henry (exportador y resumen: `4fde468`) · **Fecha:** 10-Dic-2026 · **Datos:** 19-Nov-2026 al 9-Dic-2026

**Estado: CUMPLE en lo observable; escritura denegada sin verificar.**

## Evidencia

- Reporte: [`SmartPark_Reportes.pbix`](../../../../reports/powerbi/SmartPark_Reportes.pbix) y [PDF](../../../../reports/powerbi/SmartPark_Reportes.pdf).
- Capturas de las 6 páginas: [`reportes/`](../reportes/) (`pagina-1.png` a `pagina-6.png`).
- Origen y conteos de la exportación: [README de Power BI](../../../../reports/powerbi/README.md).

## Resultado

| Criterio | Observación | Estado |
| --- | --- | --- |
| Datos reales del prototipo | 1.003 eventos válidos de un *Thing* (1.005 leídos, 0 duplicados, 2 publicaciones manuales `prueba-*` excluidas, 0 inválidos), del 19-Nov-2026 al 9-Dic-2026. Fuente `evidence_csv`: `results-3.csv`, exportado desde la consola de DynamoDB y procesado con `export_history.py --evidence`. | Cumple |
| Filtros | "Dispositivo (Thing)" y "Rango de fechas" en las 6 páginas. | Cumple |
| Indicadores | Las 6 páginas muestran valores con estos datos (resumen, ocupación, barrera por origen, saturación, permanencia y calidad). | Cumple |
| Eventos de PF-05 a PF-07 | Hay 311 eventos del 9-Dic, pero ninguno se correlacionó con un intento concreto de esas pruebas. No hay eventos con origen `voz`. | No verificado |
| El perfil no puede escribir | No hay `put-item-denegado.txt`. Los datos vienen del CSV de la consola, así que en esta prueba no se usó el perfil de solo lectura. | No verificado |

Los archivos de muestra (`resumen.json`, `muestra-*.csv`) no se guardaron. `reports/powerbi/data/` está excluido de Git.
