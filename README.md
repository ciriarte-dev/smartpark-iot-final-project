# SmartPark — Proyecto Final de Internet de las Cosas

Sistema IoT completo para un parqueo inteligente: un objeto inteligente con ESP32 que se configura en la red WiFi mediante un portal cautivo, integrado con AWS (IoT Core, IoT Rules, Lambda y DynamoDB), una skill de Alexa y reportes construidos con datos reales para la toma de decisiones.

**Asignatura:** Internet de las Cosas [SIS-234]

**Universidad:** Universidad Católica Boliviana — Cochabamba

**Semestre:** 2-2026

**Grupo:** 9

## Integrantes

- Carlos Eduardo Iriarte Rodríguez
- Isabella Catherine Montes Iñiguez
- Henry Alejandro Rivera Mendez

## Descripción del proyecto

El Proyecto Final extiende SmartPark de las Prácticas 3 y 4 hasta obtener un sistema IoT terminado:

- **Objeto inteligente (ESP32):** sensores y actuadores del parqueo, registrado como *Thing* en AWS IoT Core y sincronizado mediante su Device Shadow.
- **Configuración de red:** credenciales WiFi configuradas mediante un portal cautivo (WiFiManager), que persisten entre reinicios, con un mecanismo para volver a abrir el portal sin reprogramar el objeto.
- **Skill de Alexa:** probada en el simulador de la Alexa Developer Console, con una función Lambda de backend que consulta y modifica el Shadow del *Thing* vinculado a cada usuario.
- **Procesamiento en la Nube:** reglas de AWS IoT y funciones Lambda que almacenan los eventos en DynamoDB y ejecutan la lógica de negocio en la Nube.
- **Reportes y dashboards:** indicadores para la toma de decisiones construidos con los datos reales de DynamoDB, con filtros por *Thing* y por rango de fechas.

## Trabajo previo

- Práctica 3: [HenryRiveraM/smartpark-practica-3](https://github.com/HenryRiveraM/smartpark-practica-3)
- Práctica 4: [ciriarte-dev/smartpark-iot-practice-4-aws-alexa](https://github.com/ciriarte-dev/smartpark-iot-practice-4-aws-alexa)

## Estado

En desarrollo. Fecha límite de entrega: jueves 10 de diciembre de 2026, 17:45.