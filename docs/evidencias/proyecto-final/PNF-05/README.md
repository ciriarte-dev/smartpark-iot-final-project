# PNF-05 — Estabilidad e integridad del periodo

**Requisitos:** RNF1, RNF7 · **Informe:** [4.3](../../../informe-proyecto-final.md#43-pruebas-no-funcionales)

**Responsable:** Isabella · **Fecha:** — · **Commit del firmware probado:** — (prueba no ejecutada)

## Archivos que van en esta carpeta

- `serial.txt` — log serie completo de los ≥ 30 min, desde el reinicio del ESP32
- `eventos.csv` y `resumen.json` — exportación de `SmartParkHistory` del periodo con `export_history.py`

## Resultado

**Estado: RNF1 No verificado · RNF7 No cumple.** La carpeta no tiene `serial.txt` ni la exportación del periodo. No hubo una sesión de 30 min registrada, así que no se pueden contar reinicios ni cruzar `eventId` con el log (RNF1). La integridad (RNF7) se midió por identificador sobre la exportación del periodo con los huecos de `seq` por `bootId` de la página 6 del reporte ([capturas](../reportes/)): faltan 544 de 1171 `seq` en 15 sesiones, una integridad de 53,5 %, por debajo del 99 % exigido. Detalle en el informe, secciones 4.4 y 5.3.
