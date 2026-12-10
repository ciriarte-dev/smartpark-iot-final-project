# PF-06 — Apertura y cierre automáticos

**Requisitos:** RF13 (E2, E5, E6) · **Informe:** [4.2](../../../informe-proyecto-final.md#42-pruebas-funcionales)

**Responsable:** Henry (autor de los commits de esta evidencia) · **Fecha:** 9-Dic-2026 · **Commit del firmware probado:** no registrado; el firmware de `main` no cambia desde `fc0aa` (6-Dic-2026)

**Estado: PARCIAL.** Se observan tres ciclos físicos completos. Quedan por demostrar el bloqueo con parqueo lleno y la trazabilidad de los movimientos en AWS.

## Objetivo y condiciones iniciales

Verificar que la barrera abre al detectar un vehículo con al menos una plaza libre en modo automático y baja al despejarse la entrada. El video comienza con la barrera abajo, tres carritos estacionados y un indicador verde. El HC-SR04 y los indicadores de plaza aparecen en el cuadro. La lectura de distancia y el modo del firmware no se distinguen con certeza en la LCD.

## Procedimiento, resultado esperado y observación

Se acerca un carrito al HC-SR04 y se lo aleja de la zona de detección después de la apertura, tres veces. Se espera que el servo levante y baje el brazo durante cada paso sin una orden manual. Los tres movimientos de subida y los tres de bajada se ven en el video. La mano mueve el carrito y no se observa que toque el brazo o emita una orden en pantalla. La grabación visual no permite descartar una orden fuera de cuadro ni verificar el umbral exacto de 15 cm.

| Evidencia | Tiempo aproximado | Observación |
| --- | --- | --- |
| [Video de los ciclos](video-ciclos.mp4) | 00:00–00:03,5 | Primer acercamiento. La barrera sube hacia 00:01,5 y vuelve a bajar al despejar la entrada. |
| [Mismo video](video-ciclos.mp4) | 00:04–00:07,3 | Segundo acercamiento. La barrera sube hacia 00:05,5 y baja hacia el final del tramo. |
| [Mismo video](video-ciclos.mp4) | 00:08–00:12,5 | Tercer acercamiento. La barrera sube hacia 00:10,5 y baja hacia el final del tramo. |

**Repeticiones visibles:** 3 aperturas y 3 cierres. En algunos cuadros el carrito llega a la cuarta plaza. Eso no acredita un intento de apertura posterior con las cuatro plazas ocupadas. El mensaje `APERTURA BLOQ.` no se lee en el video.

La copia publicable dura 13,80 s y pesa 73,63 MiB. Conserva el video de 3840 × 2160 sin recodificar y omite el audio, las pistas auxiliares y los metadatos de ubicación del original.

## Evidencias pendientes

- Grabar un intento con las cuatro plazas ocupadas, mostrando los indicadores y el mensaje `APERTURA BLOQ.` en la LCD.
- Adjuntar un log Serial que confirme el modo automático y la detección durante los ciclos, si se requiere atribuir los movimientos al firmware local.
- Correlacionar el intervalo de la prueba con una captura o exportación de `SmartParkHistory` que muestre los eventos `barrier_changed` con `origin=edge` y sus horas de ocurrencia. El video no muestra DynamoDB. Véase el plan de [PNF-05](../PNF-05/).

## Cuadros extraídos

[`cuadro-1.jpg`](cuadro-1.jpg) (0,3 s, barrera abajo), [`cuadro-2.jpg`](cuadro-2.jpg) (1,8 s, barrera arriba con el carrito) y [`cuadro-3.jpg`](cuadro-3.jpg) (3,4 s, barrera abajo otra vez), extraídos de `video-ciclos.mp4` con ffmpeg para el informe (sección 4.2).
