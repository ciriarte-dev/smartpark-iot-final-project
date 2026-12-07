# RF16 · Configuración de red del ESP32

El ESP32 puede cambiar de red sin recompilar el firmware. El acceso de configuración se llama `SmartPark-Config` y tiene una clave WPA2 privada de 8 a 63 caracteres, definida como `WIFI_CONFIG_AP_PASSWORD` en el `include/secrets.h` local e ignorado por Git. La primera instalación debe definirla antes de compilar. Si falta o es inválida, el firmware conserva el control local y mantiene cerrado el portal. Las credenciales de cada red se introducen solo en el portal.

## Arquitectura y estados

El loop principal conserva los cuatro IR, el HC-SR04, el servo, el LCD y el parser Serial. La tarea FreeRTOS de red es la única que llama a WiFiManager, administra la interfaz Wi-Fi y accede a la sesión MQTT/TLS. El loop envía solicitudes y recibe una copia del estado para mostrarla por Serial. WiFiManager se ejecuta en modo no bloqueante, aunque escanear y probar una red puede ocupar la tarea de red durante varios segundos. La prueba de una contraseña tiene una ventana de hasta 10 s de asociación. El control local continúa mientras se procesa el portal.

```mermaid
stateDiagram-v2
    [*] --> RevisarPerfil
    RevisarPerfil --> Portal: Primer inicio sin perfil
    RevisarPerfil --> Asociando: Perfil guardado
    Asociando --> Conectado: Asociación e IP
    Asociando --> Portal: Primer fallo tras 15 s
    Asociando --> SinRed: Agotada la oferta de portal
    Conectado --> Asociando: Pérdida de red
    Conectado --> Portal: WIFI_CONFIG
    Portal --> Portal: Red o clave rechazada
    Portal --> Conectado: Red confirmada y guardada
    Portal --> SinRed: Cierre o 180 s sin completar
    SinRed --> Asociando: Reintento tras 30 s, con perfil
    SinRed --> Portal: WIFI_CONFIG
```

Al perder Wi-Fi, el ESP32 intenta recuperar el perfil guardado. Si tras 15 s sigue desconectado, se ofrece una ventana de portal de 180 s por interrupción. Al cerrar o vencer el portal, se vuelve a intentar la red guardada después de 30 s. Si aún no existe un perfil, se puede reabrir el portal por Serial o reiniciar la placa. No se borran credenciales por una desconexión.

El perfil confirmado de SSID y contraseña se guarda como un único registro NVS en `smartpark-wifi`, separado del presupuesto, la configuración y la deduplicación de AWS. Un intento rechazado o un reinicio antes de guardar conserva el perfil anterior. Si falla la escritura del perfil nuevo, se vuelve al anterior cuando está disponible. La primera instalación de RF16 requiere aprovisionar la red desde el portal, aunque el firmware anterior tuviera un SSID compilado.

Cada cambio de red invalida la sesión MQTT y las órdenes en cola de esa sesión. Con la red recuperada, se inicia NTP, se establece MQTT/TLS con los certificados existentes y se realiza el GET del Shadow. Se conserva el registro persistente de órdenes procesadas y el límite previo de tiempo de demostración de AWS.

## Comandos Serial a 115200 baudios

| Comando | Acción |
| --- | --- |
| `WIFI_CONFIG` | Reabre el portal de configuración. La sesión AWS se restablece después del cambio. |
| `WIFI_STATUS` | Muestra conexión, IP y si el portal está activo. |
| `WIFI_RESET CONFIRM` | Elimina solo el perfil administrado por RF16 y reabre el portal. |

La reapertura por Serial requiere acceso al USB. Basta para demostrar un cambio de red sin reflashear. Si la red anterior está fuera de alcance, el arranque o la reconexión fallida ofrecen recuperación desde el celular sin USB. Para forzar un cambio mientras la red anterior funciona, usa el acceso físico por Serial.

## Validación en la maqueta

1. Antes de cargar por primera vez, comprueba que `WIFI_CONFIG_AP_PASSWORD` esté definida en el archivo local. En el celular, conéctate a `SmartPark-Config` con esa clave. Si el aviso cautivo no aparece, abre `http://192.168.4.1/` mientras sigues conectado al AP.
2. Selecciona una red de 2,4 GHz e introduce su contraseña. Prueba primero una clave incorrecta, luego la correcta. Verifica que el ESP32 se conecte y el AP cierre. Durante el portal, prueba los cuatro IR y un ciclo de barrera.
3. Reinicia para probar la persistencia. Ejecuta `WIFI_CONFIG` para cambiar a una segunda red. Interrumpe la alimentación antes de guardar un tercer perfil y comprueba que al volver arranque con el segundo.
4. Usa `WIFI_STATUS` para comprobar la nueva IP, y `STATUS` para comprobar Wi-Fi y MQTT. Confirma en el Thing de AWS el valor `reported` del Device Shadow. Ejecuta una orden nueva de Alexa y revisa un evento `barrier_changed` en el historial tras el movimiento. Al reconectar, comprueba que una orden anterior no vuelva a accionar la barrera.

## Alcance de las pruebas

Las pruebas host usan dobles de WiFiManager, red, TLS y NVS. Cubren arranque, cambio de perfil, clave rechazada, recuperación, reinicio, reset selectivo, comandos y recuperación del Shadow. Las pruebas existentes ejecutan el loop local sin la tarea de red y verifican ambos movimientos automáticos. Quedan por validar la asociación real, los avisos cautivos de cada teléfono, la persistencia ante un corte físico, la actividad del servo durante el portal y la reconexión con AWS real. El portal es temporal y usa HTTP dentro de su AP protegido. La recepción del aviso cautivo depende del sistema operativo del celular.
