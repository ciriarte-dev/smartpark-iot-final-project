# PNF-06 — Actualidad de los reportes

**Requisitos:** RNF14 · **Hoja de registro:** [pnf-06-actualidad-reportes.md](../../hojas-registro/pnf-06-actualidad-reportes.md) · **Informe:** [4.3](../../../informe-proyecto-final.md#43-pruebas-no-funcionales)

**Responsable:** Isabella · **Fecha:** — · **Commit del firmware probado:** — (prueba no ejecutada)

## Archivos que van en esta carpeta

- `resumen-<n>.json` — `resumen.json` de cada exportación (n = 01 a 10)
- `captura-<n>.png` — página 1 del reporte tras **Actualizar** (n = 01 a 10)

## Resultado

**Estado: No verificado.** La carpeta no tiene los 10 `resumen-<n>.json` ni sus capturas. Solo hay una observación en el reporte: el último evento (`2026-12-10 00:52:16` UTC) se procesó con el exportador a las `10:52:47` UTC, unas 10 h después (página 1, [capturas](../reportes/)). Eso cumple el objetivo diario de 24 h, pero no mide los 5 min de la demo ni tiene repeticiones.
