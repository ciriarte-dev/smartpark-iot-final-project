# Hoja de registro — Bloque 4: reportes (Proyecto Final)

Prueba: PF-07 (RF17, RF18, RNF14). Procedimiento: [informe, sección 4.1](../../informe-proyecto-final.md#41-plan-de-pruebas-y-hojas-de-registro) y [reports/powerbi/README.md](../../../reports/powerbi/README.md).

- Fecha: ____________  Responsable: ______________________________
- Perfil AWS de solo lectura (nombre, sin claves): ____________
- Evidencia: `docs/evidencias/proyecto-final/PF-07/` (capturas, `resumen.json` de cada ciclo, PDF final)

## 1. Actualidad del reporte (RNF14: ≤ 5 min en la demo)

En cada ciclo: generar un evento nuevo (cubrir un IR) → t₀ = `receivedAt` del evento en DynamoDB → ejecutar `export_history.py` → **Actualizar** en Power BI → t₁ = hora en que el evento aparece en el reporte.

| # | Evento (`eventId` o hora) | t₀ (`receivedAt`) | Fin de la exportación | t₁ (visible en Power BI) | Δ t₁ − t₀ (s) | ¿Cumple? |
|---|---|---|---|---|---|---|
| 1 |  |  |  |  |  |  |
| 2 |  |  |  |  |  |  |
| 3 |  |  |  |  |  |  |
| 4 |  |  |  |  |  |  |
| 5 |  |  |  |  |  |  |
| 6 |  |  |  |  |  |  |
| 7 |  |  |  |  |  |  |
| 8 |  |  |  |  |  |  |
| 9 |  |  |  |  |  |  |
| 10 |  |  |  |  |  |  |
| | **Media / máximo** | | | | | |

## 2. Contenido del reporte

| Caso | Esperado | Observado | ¿Cumple? | Captura |
|---|---|---|---|---|
| Filtro por Thing | Segmentador `thingName` filtra las 6 páginas |  |  |  |
| Filtro por fechas | Segmentador de fecha limitado al día de la sesión |  |  |  |
| Datos de los bloques 1–3 | Eventos, aperturas y cierres coinciden con la exportación |  |  |  |
| Origen `voz` | Aperturas de PF-02 con origen `voz` (o `legado` si O1 no está desplegado: anotar cuál) |  |  |  |
| Origen `edge` | Ciclos E5/E6 de PF-03 con origen `edge` |  |  |  |
| Saturación | Episodio de parqueo lleno de PF-03 (E2) visible |  |  |  |
| Permisos | El perfil no puede escribir: un `PutItem` de prueba con el perfil es rechazado (`AccessDenied`) |  |  |  |
| PDF | Exportar el PDF con los datos de la sesión |  |  |  |
