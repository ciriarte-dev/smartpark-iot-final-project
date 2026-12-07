#include "BarrierServo.h"
#include "config.h" //cambiar por config.example.h
namespace {
int pulseForAngle(int angle) {
    return SERVO_MIN_US + (SERVO_MAX_US - SERVO_MIN_US) * angle / 180;
}
}
bool BarrierServo::begin() {
    prepared_ = true;
    return true;
}
bool BarrierServo::command(State state) {
    if (!prepared_ || (initialized_ && state == commanded_)) return false;
    if (!initialized_) {
        servo_.setPeriodHertz(SERVO_FREQUENCY_HZ);
        servo_.attach(SERVO_PIN, SERVO_MIN_US, SERVO_MAX_US);
        initialized_ = servo_.attached();
        if (!initialized_) return false;
    }
    servo_.writeMicroseconds(pulseForAngle(state == State::Open ? BARRIER_OPEN_ANGLE : BARRIER_CLOSED_ANGLE));
    commanded_ = state;
    commandTime_ = millis();
    moving_ = true;
    Serial.printf("SERVO inicio objetivo=%s t_ms=%lu recorrido_estimado_ms=%lu\n",
                  state == State::Open ? "ABRIR" : "CERRAR",
                  static_cast<unsigned long>(commandTime_), static_cast<unsigned long>(SERVO_TRAVEL_MS));
    return true;
}
bool BarrierServo::open() { return command(State::Open); }
bool BarrierServo::close() { return command(State::Closed); }
void BarrierServo::update() {
    if (!moving_) return;
    const uint32_t now = millis();
    const uint32_t elapsed = now - commandTime_;
    if (elapsed >= SERVO_TRAVEL_MS) {
        moving_ = false;
        Serial.printf("SERVO fin_estimado objetivo=%s t_ms=%lu elapsed_ms=%lu\n",
                      commanded_ == State::Open ? "ABRIR" : "CERRAR",
                      static_cast<unsigned long>(now), static_cast<unsigned long>(elapsed));
    }
}
