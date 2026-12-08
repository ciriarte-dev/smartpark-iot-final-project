# Checklist — sesión de pruebas del Proyecto Final

Hojas: [bloque 1](bloque-1-ventana-30min.md) · [bloque 2](bloque-2-portal.md) · [bloque 3](bloque-3-cortes.md) · [bloque 4](bloque-4-reportes.md). Plan: [informe, sección 4.1](../../informe-proyecto-final.md#41-plan-de-pruebas-y-hojas-de-registro).

## Avisos

1. **Límite de 60 min de AWS.** La conexión se corta a los 60 min conectados acumulados (`AWS_DEMO_MAX_CONNECTED_MS`) y no vuelve hasta reiniciar. Reiniciar el ESP32 **antes de cada bloque** y **nunca durante el bloque 1**.
2. **Integridad por `eventId` (PF-04).** Necesita el log de `eventId` de cada publicación (A1, Henry). Si no está cargado, se usa el plan B: huecos de `seq` por `bootId` en la exportación de DynamoDB. Anotar cuál se usó.
3. **Origen `voz`.** Para que el reporte tenga eventos `voz`, O1 debe estar desplegado antes del bloque 1. Si no, las órdenes por voz quedan como `legado`: anotarlo en la hoja del bloque 4.

## Antes de empezar

- [ ] Firmware final cargado; anotar commit y marca de compilación.
- [ ] Servo con fuente de 5 V propia y masa común; foto del montaje en `docs/evidencias/montaje/`.
- [ ] Skill abierta en el simulador (pestaña *Test*); `SmartParkPairingAdmin` listo para generar PIN.
- [ ] Consola de AWS: cliente MQTT, CloudWatch de `SmartParkHistoryProcessor` y de la Lambda de la skill.
- [ ] Perfil AWS de solo lectura configurado para `export_history.py`.
- [ ] Cámara ≥ 30 fps con el reloj del PC visible en cuadro.
- [ ] Router de la red A al alcance para cortarlo; segunda red B disponible.
- [ ] Carpetas `docs/evidencias/proyecto-final/bloque-1` a `bloque-4` y `PF-01` a `PF-07` creadas.

## Durante

- [ ] Bloque 1 (≈ 30 min): vincular → consultas → 10 voz → E1–E6 → almacenamiento → cambiar vinculación, desvincular y volver a vincular → `STATUS` final.
- [ ] Bloque 2: 10 configuraciones + clave incorrecta + red ausente (15 s / 180 s / 30 s) + persistencia + reapertura + borrado.
- [ ] Bloque 3: 10 cortes de 45 s + E5/E6 sin red + cola + E4.
- [ ] Bloque 4: 10 ciclos exportar + Actualizar + filtros y orígenes + PDF.

## Al terminar

- [ ] Logs serie, exportaciones de DynamoDB y de CloudWatch, videos y capturas en `docs/evidencias/proyecto-final/`.
- [ ] Hojas llenas (escaneadas o transcritas) en este directorio.
- [ ] Repetir las pruebas automáticas PA-01 a PA-03 sobre el código final y guardar las salidas en `docs/evidencias/pruebas-automaticas/`.
- [ ] Ninguna contraseña, certificado, ID de cuenta ni endpoint real en los archivos subidos.
