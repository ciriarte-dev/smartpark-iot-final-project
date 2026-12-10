# PNF-05 — Estabilidad e integridad del periodo

**Requisitos:** RNF1, RNF7 · **Hoja de registro:** [pnf-05-estabilidad-integridad.md](../../hojas-registro/pnf-05-estabilidad-integridad.md) · **Informe:** [4.3](../../../informe-proyecto-final.md#43-pruebas-no-funcionales)

**Responsable:** Isabella · **Fecha:** — · **Commit del firmware probado:** — (prueba no ejecutada)

## Archivos que van en esta carpeta

- `serial.txt` — log serie completo de los ≥ 30 min, desde el reinicio del ESP32
- `eventos.csv` y `resumen.json` — exportación de `SmartParkHistory` del periodo con `export_history.py`

## Resultado

**Estado: No verificado.** La carpeta no tiene `serial.txt` ni la exportación del periodo. No hubo una sesión de 30 min registrada, así que no se pueden contar reinicios ni cruzar `eventId` con el log. La integridad por `bootId` que calcula el reporte (página 6, [capturas](../reportes/)) usa otra fuente y se analiza en el informe, secciones 4.4 y 5.3.
