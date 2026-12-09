# Checklist — pruebas nuevas del Proyecto Final

Plan: [informe, 4.1](../../informe-proyecto-final.md#41-plan-de-pruebas). Las pruebas PF-01 a PF-04, PNF-01 y PNF-02 son heredadas de la P4 y no se repiten.

## Antes

- [ ] Firmware final cargado; anotar el commit en cada hoja.
- [ ] Skill abierta en el simulador (*Test → Development*) y vinculada al Thing.
- [ ] Perfil de AWS de solo lectura configurado para `export_history.py`; `tzdata` instalado en Windows.
- [ ] Cámara ≥ 30 fps con el reloj del PC en cuadro.
- [ ] Carpetas `docs/evidencias/proyecto-final/PF-05` a `PF-08` y `PNF-03` a `PNF-06` creadas.

## Orden

1. [ ] **Reiniciar el ESP32** (la conexión con AWS se corta a los 60 min conectados) y abrir el log serie de PNF-05.
2. [ ] [PNF-05](pnf-05-estabilidad-integridad.md), 30 min sin reiniciar, con estas pruebas dentro:
   - [ ] [PF-06](pf-06-apertura-cierre-automaticos.md): 3 ciclos + parqueo lleno.
   - [ ] [PNF-04](pnf-04-respuesta-logica-automatica.md): 10 aperturas y 10 cierres.
   - [ ] [PF-07](pf-07-cierre-bloqueado-e3.md): 3 cierres bloqueados + 3 aceptados.
3. [ ] Exportar `SmartParkHistory` del periodo y cruzar por `eventId` (PNF-05).
4. [ ] **Reiniciar el ESP32.** [PF-05](pf-05-portal.md) (4 casos) y [PNF-03](pnf-03-tiempo-configuracion-red.md) (10 configuraciones).
5. [ ] [PF-08](pf-08-reportes.md) y [PNF-06](pnf-06-actualidad-reportes.md) (10 ciclos de exportar y **Actualizar**).

## Después

- [ ] Logs, exportaciones, videos y capturas en `docs/evidencias/proyecto-final/<ID>/`.
- [ ] Hojas llenas (transcritas o escaneadas) en este directorio.
- [ ] Pruebas automáticas PA-01 a PA-03 sobre el commit final; salidas en `docs/evidencias/proyecto-final/pruebas-automaticas/`.
- [ ] Ninguna contraseña, certificado, ID de cuenta ni endpoint real en los archivos subidos.
