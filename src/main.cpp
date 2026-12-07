#include <Arduino.h>
#include "config.h" //cambiar por config.example.h
#include "UltrasonicSensor.h"
#include "BarrierServo.h"
#include "SerialCommands.h"
#include "AwsIoTManager.h"
#include "ParkingDisplay.h"
#include "AutomaticBarrier.h"
namespace {
UltrasonicSensor sensor;
BarrierServo barrier;
SerialCommands commands;
AwsIoTManager aws;
Parking parking;
ParkingDisplay display;
AutomaticBarrier automaticBarrier;
uint32_t lastAwsStatusMs = 0;
uint32_t lastSampleMs = 0;

void printCloseDiagnostics(bool force = false, bool explicitOrder = false) {
    using State = AutomaticBarrier::State;
    constexpr const char* states[] = {"ESPERANDO_VEHICULO", "CONFIRMANDO_PRESENCIA", "ABRIENDO", "ABIERTA",
        "CERRANDO", "ESPERANDO_REARME"};
    constexpr const char* entranceReasons[] = {"SIN_MEDICION", "LECTURA_VENCIDA", "TIMEOUT", "FUERA_DE_RANGO",
        "DISTANCIA_AMBIGUA", "VEHICULO_DETECTADO", "FALTA_CONFIRMAR_AUSENCIA", "AUSENCIA_CONFIRMADA"};
    const uint32_t now = millis();
    const auto state = automaticBarrier.state();
    const auto entrance = automaticBarrier.entranceStatus(sensor, now);
    const auto mode = parking.state().mode;
    static auto lastState = state;
    static auto lastEntrance = entrance;
    static auto lastMode = mode;
    static uint32_t lastPrintedAt = 0;
    const bool monitoring = state == State::Open;
    const bool changed = state != lastState || mode != lastMode || (monitoring && entrance != lastEntrance);
    if (!force && !changed && (!monitoring || now - lastPrintedAt < 1000)) return;
    lastState = state;
    lastEntrance = entrance;
    lastMode = mode;
    lastPrintedAt = now;
    Serial.printf("CIERRE t_ms=%lu estado=%s modo=%s entrada=%s orden_explicita=%s\n",
                  static_cast<unsigned long>(now), states[static_cast<unsigned>(state)], parkingMode(mode),
                  entranceReasons[static_cast<unsigned>(entrance)],
                  explicitOrder ? "SI" : "NO");

}

void printBarrier() {
    if (!barrier.initialized()) { Serial.println("Barrera: sin posicion estimada"); return; }
    Serial.print("Barrera ordenada: ");
    Serial.println(barrier.commandedState() == BarrierServo::State::Open ? "ABIERTA" : "CERRADA");
    Serial.println(barrier.moving() ? "Movimiento: en curso (estimado)" : "Posicion: estimada por tiempo, sin confirmacion fisica");
}
void printDistance() {
    const auto& reading = sensor.lastMeasurement();
    switch (reading.status) {
    case UltrasonicSensor::ReadingStatus::Valid:
        Serial.print("Distancia: "); Serial.print(reading.distanceCm, 1); Serial.println(" cm"); break;
    case UltrasonicSensor::ReadingStatus::Timeout: Serial.println("Distancia: invalida (timeout)"); break;
    case UltrasonicSensor::ReadingStatus::OutOfRange: Serial.println("Distancia: invalida (fuera de rango)"); break;
    default: Serial.println("Distancia: sin medicion"); break;
    }
    if (reading.status != UltrasonicSensor::ReadingStatus::NotMeasured) {
        Serial.print("Edad lectura (ms): "); Serial.println(static_cast<uint32_t>(millis() - reading.timestampMs));
    }
    Serial.print("Vehiculo detectado: ");
    switch (sensor.presence()) {
    case UltrasonicSensor::Presence::Present: Serial.println("SI"); break;
    case UltrasonicSensor::Presence::Absent: Serial.println("NO"); break;
    default: Serial.println("DESCONOCIDO"); break;
    }
}
void printSlot1() {
    const auto& pins = SLOT_PINS[0];
    constexpr const char* names[] = {"DESCONOCIDO", "LIBRE", "OCUPADO"};
    const auto state = parking.state().slots[0];
    Serial.printf("Slot 1: IR GPIO %u=%d (activo=%u); estado=%s; rojo GPIO %u=%s; verde GPIO %u=%s\n",
        unsigned(pins.ir), digitalRead(pins.ir), unsigned(IR_OCCUPIED_LEVEL),
        names[static_cast<uint8_t>(state)], unsigned(pins.red),
        state == Parking::Slot::Occupied ? "ON" : "OFF", unsigned(pins.green),
        state == Parking::Slot::Free ? "ON" : "OFF");
    const auto error = display.probe();
    Serial.printf("LCD 0x%02X: %s (I2C=%u)\n", unsigned(LCD_I2C_ADDRESS),
        error ? "error I2C" : (display.initialized() ? "inicializada; responde" : "responde; inicializando"),
        unsigned(error));
}
void execute(SerialCommands::Command cmd) {
    using C = SerialCommands::Command;
    switch (cmd) {
    case C::Open:
    case C::Close: {
        const bool open = cmd == C::Open;
        if (open && parking.state().openingBlocked()) {
            aws.noteSerialCommand(open, true);
            Serial.println("Apertura bloqueada: sin plazas confirmadas");
        } else if (!open && !automaticBarrier.entranceClear(millis())) {
            aws.noteSerialCommand(open, true);
            Serial.println("Cierre bloqueado: entrada no confirmada libre");
            printCloseDiagnostics(true, true);
        } else if (barrier.moving() && open != (barrier.commandedState() == BarrierServo::State::Open)) {
            aws.noteSerialCommand(open, true);
            Serial.println("Orden bloqueada: barrera en movimiento");
        } else {
            const bool moved = open ? barrier.open() : barrier.close();
            aws.noteSerialCommand(open, false, barrier.initialized(), moved);
        }
        printBarrier();
        break;
    }
    case C::Status: printDistance(); printBarrier(); printCloseDiagnostics(true); aws.printStatus(); break;
    case C::Distance: printDistance(); break;
    case C::Slot1: printSlot1(); break;
    case C::LcdReset:
        display.reinitialize(millis());
        Serial.println("LCD: reinicializacion solicitada. Usa SLOT1 para consultar el estado.");
        break;
    case C::WifiConfig: aws.requestWifiConfiguration(); break;
    case C::WifiStatus: aws.printWifiStatus(); break;
    case C::WifiReset: aws.requestWifiConfiguration(true); break;
    case C::Help:
        Serial.println("Comandos: OPEN, CLOSE, STATUS, DISTANCE, SLOT1, LCDRESET, WIFI_CONFIG, WIFI_STATUS, WIFI_RESET CONFIRM, HELP");
        break;
    case C::Invalid: Serial.println("Comando invalido o demasiado largo. Use HELP."); break;
    case C::None: break;
    }
}
}
void setup() {
    Serial.begin(SERIAL_BAUD);
    sensor.begin();
    automaticBarrier = AutomaticBarrier{};
    barrier.begin();
    parking.begin();
    display.begin();
    if (!aws.begin(parking)) Serial.println("AWS: no se pudo iniciar tarea; modo local disponible");
    lastSampleMs = millis();
    Serial.println("=== SmartPark V2 - ESP32 ===");
    Serial.println("Sistema iniciado. HC-SR04: pines configurados, funcionamiento no verificado.");
    printBarrier();
    execute(SerialCommands::Command::Help);
}
void loop() {
    barrier.update();
    aws.observeBarrier(barrier);
    parking.update(millis());
    const uint32_t now = millis();
    if (now - lastSampleMs >= SENSOR_INTERVAL_MS) {
        lastSampleMs = now;
        sensor.measure();
        automaticBarrier.sample(sensor);
        printDistance();
    }
    // One explicit local barrier request per loop, prioritizing the newest.
    using C = SerialCommands::Command;
    C serialBarrier = C::None;
    for (size_t i = 0; i < SERIAL_BYTES_PER_LOOP && Serial.available() > 0; ++i) {
        const auto command = commands.feed(static_cast<char>(Serial.read()));
        if (command == C::Open || command == C::Close) serialBarrier = command;
        else execute(command);
    }
    const bool awsOrder = aws.applyPending(barrier, parking, serialBarrier != C::None,
                                          automaticBarrier.entranceClear(millis()));
    execute(serialBarrier);
    using Movement = AutomaticBarrier::Movement;
    const bool explicitOrder = awsOrder || serialBarrier != C::None;
    const auto motion = automaticBarrier.update(millis(), parking, barrier, explicitOrder);
    if (motion != Movement::None) {
        aws.noteAutomaticMotion();
        Serial.println(motion == Movement::Closing ? "Cierre automatico: ausencia detectada"
                                                    : "Apertura automatica");
    }
    printCloseDiagnostics(false, explicitOrder);
    aws.tick(barrier, sensor, parking);
    display.update(millis(), parking.state(), barrier);
    if (static_cast<uint32_t>(now-lastAwsStatusMs) >= AWS_STATUS_INTERVAL_MS) {
        lastAwsStatusMs = now; aws.printStatus();
    }
}
