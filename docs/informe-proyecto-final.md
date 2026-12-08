# Proyecto Final — Sistema IoT con AWS, Alexa y Reportes para la Toma de Decisiones

**SmartPark — Objeto inteligente configurable mediante portal cautivo, integrado con AWS (IoT Core, IoT Rules, Lambda y DynamoDB), Alexa y reportes en Power BI para la toma de decisiones**

**Carrera:** Ingeniería de Sistemas

**Docente:** Eduardo Enrique Marin Garcia

**Asignatura:** Internet de las Cosas [SIS-234]

**Semestre:** 2-2026

**Grupo:** 9

**Integrantes:**

- Carlos Eduardo Iriarte Rodriguez
- Isabella Catherine Montes Iñiguez
- Henry Alejandro Rivera Mendez

**Repositorio:** <https://github.com/ciriarte-dev/smartpark-iot-final-project>

**Fecha de entrega:** 10-Dic-2026

**Commit evaluado:** <!-- PENDIENTE: hash del último commit de main antes de la entrega. Lo aporta Carlos en la pasada final (Sesión 6). -->

**Convención de estados:** ✅ Cumple · ⚠️ Cumple parcialmente · ❌ No cumple · 🔬 Verificado solo con prueba automática · ⬜ No verificado · — No aplica.

**Informe anterior:** [Práctica 4](informe-practica-4.md) (base de este informe; no se modifica).

---

## Índice

1. [Caso de Uso y Requerimientos](#1-caso-de-uso-y-requerimientos)
2. [Análisis y Diseño](#2-análisis-y-diseño)
3. [Desarrollo e Implementación](#3-desarrollo-e-implementación)
4. [Pruebas y Validaciones](#4-pruebas-y-validaciones)
5. [Resultados](#5-resultados)
6. [Atención de observaciones de la Práctica 4 (RF19)](#6-atención-de-observaciones-de-la-práctica-4-rf19)
7. [Conclusiones](#7-conclusiones)
8. [Recomendaciones](#8-recomendaciones)
9. [Anexos](#9-anexos)

---

## 1. Caso de Uso y Requerimientos

### 1.1 Caso de uso final y ampliación respecto a la Práctica 4

<!-- PENDIENTE: problema, actores y tabla de ampliación P4 → Proyecto Final (portal cautivo RF16, cierre automático de la barrera, reportes implementados RF17/RF18). Fuente: informe-practica-4.md §1.1, src/WifiProvisioning.cpp, include/AutomaticBarrier.h, reports/powerbi/. Responsable: Carlos (Sesión 1). -->

### 1.2 Justificación de los objetos, sensores y actuadores

<!-- PENDIENTE: por qué un solo objeto inteligente; HC-SR04, 4 IR, SG90, LEDs, LCD; pulsador de reapertura del portal si se agrega. Fuente: informe-practica-4.md §1.2, include/config.example.h. Responsable: Carlos (Sesión 1); pulsador a confirmar con el grupo. -->

### 1.3 Requerimientos funcionales

<!-- PENDIENTE: RF1–RF19 con enlace a la línea de código que implementa cada uno. Fuente: Proyecto_final.md §2.1, informe-practica-4.md §1.3, src/, lambda/, alexa/, reports/powerbi/. Responsable: Carlos (Sesión 1). -->

### 1.4 Requerimientos no funcionales

<!-- PENDIENTE: RNF de la P3 y la P4 más los nuevos (estabilidad ≥ 30 min, configuración de red, actualidad de los reportes, costo ampliado), con valor objetivo y método de medición según Proyecto_final.md §2.2. Responsable: Carlos (Sesión 1). -->

### 1.5 Trazabilidad de los requerimientos

<!-- PENDIENTE: matriz requisito → componente → diagrama → prueba. Fuente: secciones 1.3, 1.4, 2 y 4. Responsable: Carlos (Sesión 1). -->

## 2. Análisis y Diseño

### 2.1 Diagrama de bloques

<!-- PENDIENTE: actualizar docs/diagrams/01-bloques.mmd con el portal cautivo y la alimentación de 5 V del servo. Responsable: Carlos (Sesión 2). -->

### 2.2 Diagrama de arquitectura

<!-- PENDIENTE: arquitectura por capas (objeto → AWS IoT Core → Lambdas → DynamoDB → Power BI / Alexa) con la skill stack-diagram; reemplaza docs/diagrams/02-arquitectura. Responsable: Carlos (Sesión 2). -->

### 2.3 Diagrama de circuito

<!-- PENDIENTE: actualizar docs/diagrams/03-circuito.excalidraw con la fuente de 5 V del servo, masa común, capacitor y pulsador (si se agrega). Montaje real a confirmar con el grupo (O3). Responsable: Carlos (Sesión 2). -->

### 2.4 Diagramas de clases

<!-- PENDIENTE: actualizar 04-clases-firmware (WifiProvisioning, AutomaticBarrier) y 05-clases-lambdas. Fuente: include/, lambda/. Responsable: Carlos (Sesión 2). -->

### 2.5 Diagramas de secuencia

<!-- PENDIENTE: actualizar 06–10 al sistema final (V2 de la skill, cierre automático, order_rejected si se implementa). Responsable: Carlos (Sesión 2). -->

### 2.6 Lógica de control (Edge / Nube)

<!-- PENDIENTE: estados de control, plaza y barrera (11, 11b, 12) con el cierre automático; justificación de la ubicación Edge / Nube. Fuente: src/Parking.cpp, include/AutomaticBarrier.h. Responsable: Carlos (Sesión 2). -->

### 2.7 Arranque y configuración de red

<!-- PENDIENTE: diagrama de estados docs/diagrams/14-arranque-red.mmd (portal cautivo, reconexión MQTT y reapertura del portal) y su explicación. Fuente: src/WifiProvisioning.cpp, docs/rf16-wifimanager.md. Responsable: Carlos (diagrama en Sesión 1, texto en Sesión 2). -->

### 2.8 Especificación del documento Shadow

<!-- PENDIENTE: estructura desired / reported final, incluido orden_barrera (V2). Fuente: src/AwsIoTManager.cpp, informe-practica-4.md §2.7. Responsable: Carlos (Sesión 2). -->

### 2.9 Modelo de datos de DynamoDB

<!-- PENDIENTE: tablas, claves e índices frente a los patrones de acceso de los reportes. Fuente: docs/diagrams/13-modelo-datos.mmd, lambda/, aws/history/. Responsable: Carlos (Sesión 2). -->

### 2.10 Reglas de AWS IoT y funciones Lambda

<!-- PENDIENTE: SQL de las reglas, acciones y responsabilidad de cada Lambda. Fuente: aws/, lambda/. Responsable: Carlos (Sesión 2). -->

### 2.11 Política de reporte

<!-- PENDIENTE: cuándo publica el objeto (por cambio, periódico, presupuesto del Shadow) y justificación de la frecuencia. Fuente: include/ShadowBudget.h, src/HistoryPublisher.cpp. Responsable: Carlos (Sesión 2). -->

### 2.12 Diseño de la skill de Alexa

<!-- PENDIENTE: intents, slots y frases del modelo final. Fuente: alexa/es-US.smartpark-v2.final.json, lambda/handlers/. Responsable: Carlos (Sesión 2). -->

### 2.13 Diseño de reportes y dashboards

<!-- PENDIENTE: tabla indicador → decisión que apoya → consulta / patrón de acceso de DynamoDB → flujo hasta Power BI (RF18); justificación de Power BI frente a alternativas. Fuente: docs/mockups/, reports/powerbi/. Responsable: Carlos (Sesión 2). -->

## 3. Desarrollo e Implementación

### 3.1 Estructura del código

<!-- PENDIENTE: organización de src/, include/, lambda/, alexa/, reports/ y convenciones. Responsable: Carlos (Sesión 3). -->

### 3.2 Portal cautivo (WiFiManager)

<!-- PENDIENTE: AP, tiempos, persistencia en NVS, comandos serie y mecanismo de reapertura; parámetros propios si existen. Fuente: include/WifiProvisioning.h, src/WifiProvisioning.cpp, docs/rf16-wifimanager.md. Responsable: Carlos (Sesión 3). -->

### 3.3 Configuraciones de AWS y permisos

<!-- PENDIENTE: Thing, política de IoT, reglas, roles IAM de cada Lambda y regla, tablas; mínimo privilegio aplicado o justificado (O4). Lo que dependa de la consola lo confirma Henry. Fuente: aws/, lambda/iam/, docs/aws-iot-policy.example.json. Responsable: Carlos (Sesión 3) + Henry. -->

### 3.4 Configuraciones de Alexa

<!-- PENDIENTE: skill, invocación, endpoint Lambda (sin ARN real), vinculación. Fuente: alexa/, docs/alexa-practica-4.md. Responsable: Carlos (Sesión 3). -->

### 3.5 Reportes: herramienta, acceso a datos y permisos

<!-- PENDIENTE: export_history.py (DescribeTable y Query), CSV, Power Query, DAX, tema; frecuencia de actualización y permisos de solo lectura. Fuente: reports/powerbi/. Responsable: Carlos (Sesión 3) + Isabella. -->

## 4. Pruebas y Validaciones

### 4.1 Plan de pruebas y hojas de registro

<!-- PENDIENTE: plan con las condiciones de Proyecto_final.md §2.2 (≥ 10 repeticiones, integridad por eventId / seq, objeto físico, evidencias en el repositorio). Fuente: docs/evidencias/hojas-registro/. Responsable: Isabella (datos) + Carlos (Sesión 4). -->

### 4.2 Pruebas funcionales

<!-- PENDIENTE: frases de la skill, portal cautivo, almacenamiento, cada regla de control y reportes. Responsable: Isabella (datos) + Carlos (Sesión 4). -->

### 4.3 Pruebas no funcionales

<!-- PENDIENTE: media y máximo de cada medición; estabilidad ≥ 30 min; configuración de red; actualidad de los reportes. Responsable: Isabella (datos) + Carlos (Sesión 4). -->

### 4.4 Análisis de fallas, correcciones y nueva medición

<!-- PENDIENTE: fichas de falla con diagnóstico, corrección y nueva medición (O12). Fuente: informe-practica-4.md §4.4 (F1–F13). Responsable: Equipo + Carlos (Sesión 4). -->

### 4.5 Pruebas automáticas

<!-- PENDIENTE: resultados de test/ y lambda/tests/ sobre el código final. Fuente: docs/evidencias/pruebas-automaticas/. Responsable: Henry / Isabella (ejecución) + Carlos (Sesión 4). -->

## 5. Resultados

### 5.1 Matriz de cumplimiento

<!-- PENDIENTE: estado de RF1–RF19 con la convención de estados y enlace a la evidencia. Responsable: Carlos (Sesión 5). -->

### 5.2 Resultados no funcionales

<!-- PENDIENTE: valor objetivo frente a media y máximo medidos. Responsable: Carlos (Sesión 5). -->

### 5.3 Datos almacenados e integridad por identificador

<!-- PENDIENTE: muestra de DynamoDB y cruce uno a uno por eventId / seq. Fuente: docs/evidencias/, reports/powerbi/data/. Responsable: Isabella (exportación) + Carlos (Sesión 5). -->

### 5.4 Indicadores obtenidos en los reportes

<!-- PENDIENTE: valores reales de cada indicador con datos del proyecto final y la decisión que permiten. Fuente: reports/powerbi/SmartPark_Reportes.pdf actualizado. Responsable: Isabella (reporte) + Carlos (Sesión 5). -->

### 5.5 Análisis de la decisión Edge / Nube

<!-- PENDIENTE: análisis con los tiempos medidos. Responsable: Carlos (Sesión 5). -->

### 5.6 Desviaciones

<!-- PENDIENTE: diferencias entre lo diseñado y lo implementado o medido. Responsable: Carlos (Sesión 5). -->

### 5.7 Costo ampliado

<!-- PENDIENTE: costo de la P4 más la herramienta de reportes y el acceso a datos. Fuente: informe-practica-4.md §5.6. Responsable: Carlos (Sesión 5). -->

## 6. Atención de observaciones de la Práctica 4 (RF19)

<!-- PENDIENTE: tabla ID · Observación · Acción (o justificación) · Evidencia · Estado para O1–O14 y las acciones prometidas en informe-practica-4.md §4.4, §5.5 y §7.1. Responsable: Carlos (Sesión 1, cierre en Sesión 5). -->

## 7. Conclusiones

<!-- PENDIENTE: conclusiones fundamentadas en los resultados medidos. Responsable: Carlos (Sesión 5). -->

## 8. Recomendaciones

<!-- PENDIENTE: recomendaciones técnicas hacia un uso real. Responsable: Carlos (Sesión 5). -->

## 9. Anexos

### 9.1 Glosario

<!-- PENDIENTE: términos técnicos usados en el informe. Responsable: Carlos (Sesión 5). -->

### 9.2 Referencias

<!-- PENDIENTE: documentación oficial citada (AWS, Alexa, WiFiManager, Power BI). Responsable: Carlos (Sesión 5). -->

### 9.3 Evidencias de las pruebas

<!-- PENDIENTE: índice de docs/evidencias/ (logs serie, CloudWatch, DynamoDB, fotos, videos). Responsable: Isabella + Carlos (Sesión 4). -->

### 9.4 Configuraciones exportadas

<!-- PENDIENTE: enlaces a política de IoT, reglas, roles IAM, tablas, modelo de la skill, acceso a datos y plantilla de configuración (sin secretos). Responsable: Henry + Carlos (Sesión 3). -->

### 9.5 Diagramas

<!-- PENDIENTE: índice de docs/diagrams/ con fuente e imagen. Responsable: Carlos (Sesión 2). -->

### 9.6 Reportes

<!-- PENDIENTE: enlaces a SmartPark_Reportes.pbix, el PDF exportado y las capturas con datos reales. Responsable: Isabella + Carlos (Sesión 5). -->
