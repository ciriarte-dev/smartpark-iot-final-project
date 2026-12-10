# PF-07 — Cierre bloqueado por E3

**Requisitos:** RF13 (E3) · **Informe:** [4.2](../../../informe-proyecto-final.md#42-pruebas-funcionales)

**Responsable:** Henry (autor de los commits de esta evidencia) · **Fecha:** 9-Dic-2026 · **Commit del firmware probado:** no registrado; el firmware de `main` no cambia desde `fc0aa` (6-Dic-2026)

**Estado: PARCIAL.** Se ven tres solicitudes de cierre en el simulador de Alexa y, tras cada una, la barrera abierta con el carrito frente al sensor. Quedan pendientes los cierres con la entrada libre y la confirmación en el Shadow.

## Objetivo y condiciones iniciales

Verificar que un cierre solicitado desde Alexa se bloquea con un vehículo en la entrada y se ejecuta con la entrada libre. En las tomas de la maqueta el carrito está frente al HC-SR04 y la barrera está levantada. La grabación alterna entre el simulador y la maqueta.

## Procedimiento, resultado esperado y observación

En el simulador aparece la orden «baja» y la respuesta «Solicité cerrar la barrera». Se espera que el ESP32 conserve la barrera abierta con el carrito presente y reporte que bloqueó el cierre. Al volver la cámara a la maqueta, el brazo aparece levantado. La respuesta del simulador acredita la solicitud de cierre. La barrera queda fuera de cuadro mientras se muestra el simulador y no hay un registro del resultado de la orden en el dispositivo.

| Evidencia | Tiempo aproximado | Observación |
| --- | --- | --- |
| [Video del cierre bloqueado](video-cierre.mp4) | 00:08 y 00:11–00:16 | Primera solicitud visible y vista posterior de la barrera abierta con el carrito. |
| [Mismo video](video-cierre.mp4) | 00:20 y 00:22–00:26 | Segunda solicitud visible y vista posterior de la misma condición física. |
| [Mismo video](video-cierre.mp4) | 00:30 y 00:32–00:35,6 | Tercera solicitud visible. La toma final aún muestra el carrito y la barrera arriba. |

**Repeticiones visibles:** 3 solicitudes con presencia y 0 cierres con entrada libre. El video termina con el carrito frente al sensor. No se observa su retirada ni se puede comprobar el bloqueo durante los períodos en que la cámara apunta al simulador.

La copia publicable dura 35,60 s y pesa 12,05 MiB. Se comprimió a 1080p porque el MOV original pesa 191,21 MiB y supera el límite de GitHub. Se enmascararon los identificadores de sesión, cuenta y aplicación, y se conservaron ventanas legibles del diálogo. Se omitieron el audio y los metadatos de ubicación. Las máscaras mantienen la duración y las marcas de tiempo. [Límite de archivos en GitHub](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)

## Evidencias pendientes

- Adjuntar capturas del Classic Device Shadow tras las solicitudes con presencia. Buscar `state.reported.ultima_orden.resultado = "bloqueada"` y correlacionar cada captura con su intento.
- Retirar el carrito y grabar tres cierres solicitados con la entrada libre. Si es posible, mostrar el simulador y el servo en un mismo encuadre.

## Cuadros extraídos

[`cuadro-1.jpg`](cuadro-1.jpg) (8,0 s, simulador con «baja» y las respuestas anteriores a `1cb9985`) y [`cuadro-2.jpg`](cuadro-2.jpg) (12,0 s, barrera arriba con el carrito en la entrada), extraídos de `video-cierre.mp4` con ffmpeg para el informe (sección 4.2). El cuadro del simulador no muestra identificadores de sesión ni de cuenta.
