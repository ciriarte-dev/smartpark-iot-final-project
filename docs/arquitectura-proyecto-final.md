# Arquitectura de SmartPark

SmartPark gestiona un parqueo de cuatro plazas con una barrera de entrada. Un ESP32 DOIT DevKit V1 lee cuatro sensores infrarrojos de ocupación y un ultrasónico HC-SR04 frente a la barrera. Usa LEDs y una pantalla LCD para indicar el estado local, y un servo SG90 para mover la barrera. En modo automático, el ESP32 bloquea la apertura cuando el parqueo está lleno. La indicación local funciona sin conexión.

## Control y estado

Alexa consulta el parqueo vinculado al usuario a través de `SmartParkAlexaBackend`. La Lambda lee el Device Shadow en AWS IoT Core y escribe las órdenes en `state.desired`. El ESP32 aplica las reglas locales y publica su estado observado en `state.reported`. El dispositivo se comunica con AWS mediante MQTT sobre TLS.

## Historial y reportes

El ESP32 publica eventos en `smartpark/<thingName>/history/v1`. La regla `SmartParkHistoryIngest` envía esos mensajes a `SmartParkHistoryProcessor`, que valida los eventos y los guarda en la tabla `SmartParkHistory` de DynamoDB. El proyecto final pide reportes sobre esos datos, con filtros por dispositivo y rango de fechas. La Práctica 4 conserva los mockups en [docs/mockups](mockups/).

## Punto de partida del proyecto final

La Práctica 3 integró el prototipo de barrera con el Device Shadow. La [Práctica 4](../README-practica-4.md) aporta el firmware de cuatro plazas, las Lambdas, las plantillas de AWS, el modelo de Alexa y las pruebas. La base importada corresponde al commit [`49b544f`](https://github.com/ciriarte-dev/smartpark-iot-practice-4-aws-alexa/commit/49b544fdfaa5bab15151ad0cfac35b6c47f11563).

El [README del proyecto final](../README.md) pide añadir un portal cautivo con WiFiManager que guarde las credenciales de red entre reinicios y pueda reabrirse sin reprogramar el ESP32. También pide verificar la integración en el simulador de Alexa y completar los reportes con datos reales de DynamoDB.
