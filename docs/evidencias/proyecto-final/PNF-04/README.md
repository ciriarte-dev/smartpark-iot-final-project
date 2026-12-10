# PNF-04 — Respuesta de la lógica automática

**Requisitos:** RNF9 (E5, E6) · **Informe:** [4.3](../../../informe-proyecto-final.md#43-pruebas-no-funcionales)

**Medición:** Carlos, 10-Dic-2026, sobre el video de [PF-06](../PF-06/) (grabado por Henry) · **Commit del firmware probado:** no registrado; el firmware de `main` no cambia desde `fc0aa` (6-Dic-2026)

**Estado: PARCIAL.** No se grabaron videos propios de PNF-04. Se midieron los 3 ciclos de [`video-ciclos.mp4`](../PF-06/video-ciclos.mp4) en lugar de 10 + 10.

## Método

`python tools/medir_videos.py pts` indica 414 cuadros a 30 fps constantes (13,768 s). Los cuadros se revisaron con `tools/medir_videos.py hoja --recorte 1620:1050:2220:450`, que rotula cada cuadro con su `pts_time`. Δt = t₁ − t₀ y la incertidumbre es ±1 cuadro (±0,033 s).

- **Apertura (E5):** t₀ es el primer cuadro con el carrito frente al HC-SR04 y t₁ el primer cuadro con el brazo vertical.
- **Cierre (E6):** t₀ es el primer cuadro con el carrito fuera del frente del sensor y t₁ el primer cuadro con el brazo horizontal.

El video no muestra la distancia medida. La detección real ocurre en algún momento después de t₀, en la apertura cuando el carrito cruza los 15 cm y en el cierre cuando el sensor deja de ver el carrito y la mano. En el cierre, el antebrazo del operador sigue sobre el sensor unos 0,3–0,5 s después de que sale el carrito. Por eso cada Δt es una **cota superior** del tiempo de respuesta del firmware. La cámara se mueve durante la toma, lo que agrega incertidumbre a la elección de t₀.

## Resultado

Detalle por ciclo en [`mediciones.csv`](mediciones.csv).

| Caso | n | Δt por ciclo (s) | Media (s) | Máximo (s) | Criterio | Resultado |
| --- | ---: | --- | ---: | ---: | --- | --- |
| Apertura (E5) | 3 | 1,20 · 1,27 · 1,83 | 1,43 | 1,83 | ≤ 2,7 s | Dentro del criterio |
| Cierre (E6) | 3 | 0,73 · 1,17 · 1,03 | 0,98 | 1,17 | ≤ 1,2 s | Dentro del criterio, con 0,03 s de margen |

El brazo completa el recorrido en unos 0,2 s (6 cuadros), menos que los 700 ms de `SERVO_TRAVEL_MS`.

## Falta para cumplir el plan

- 10 aperturas y 10 cierres, con la cámara fija y el carrito retirado sin que la mano quede sobre el sensor.
- El log Serial con `SERVO inicio` / `SERVO fin_estimado` y la hora del PC para fijar t₀ por la detección y no por la imagen.

[`cuadros-apertura-ciclo1.jpg`](cuadros-apertura-ciclo1.jpg): cuadros #45 a #52 del ciclo 1 rotulados con `pts_time`; el brazo queda vertical en el #52 (1,733 s), que es t₁.
