#pragma once
#include "BarrierServo.h"
#include "Parking.h"
#include "UltrasonicSensor.h"

class AutomaticBarrier {
public:
    enum class Movement { None, Opening, Closing };
    enum class State {
        WaitingForVehicle, ConfirmingPresence, Opening, Open,
        Closing, WaitingForRearm
    };
    enum class EntranceStatus { NotMeasured, Stale, Timeout, OutOfRange, Ambiguous, Present, ConfirmingClear, Clear };
    State state() const { return state_; }

    EntranceStatus entranceStatus(const UltrasonicSensor& sensor, uint32_t now) const {
        using Reading = UltrasonicSensor::ReadingStatus;
        const auto status = sensor.lastMeasurement().status;
        if (status == Reading::NotMeasured) return EntranceStatus::NotMeasured;
        if (!fresh(now)) return EntranceStatus::Stale;
        if (status == Reading::Timeout) return EntranceStatus::Timeout;
        if (status == Reading::OutOfRange) return EntranceStatus::OutOfRange;
        if (candidate_ == UltrasonicSensor::Presence::Present) return EntranceStatus::Present;
        if (candidate_ == UltrasonicSensor::Presence::Unknown) return EntranceStatus::Ambiguous;
        return entranceClear(now) ? EntranceStatus::Clear : EntranceStatus::ConfirmingClear;
    }
    // Called once per new HC-SR04 measurement, never once per loop iteration.
    void sample(const UltrasonicSensor& sensor) {
        const auto& reading = sensor.lastMeasurement();
        auto presence = UltrasonicSensor::Presence::Unknown;
        if (reading.status == UltrasonicSensor::ReadingStatus::Valid) {
            if (reading.distanceCm >= VEHICLE_DETECTION_CM + DETECTION_HYSTERESIS_CM)
                presence = UltrasonicSensor::Presence::Absent;
            else if (sensor.presence() == UltrasonicSensor::Presence::Present)
                presence = UltrasonicSensor::Presence::Present;
        }
        if (!fresh(reading.timestampMs) || presence != candidate_) count_ = 0;
        candidate_ = presence;
        sampledAt_ = reading.timestampMs;
        if (presence == UltrasonicSensor::Presence::Unknown || count_ == stableSamples) return;
        ++count_;
    }

    bool entranceClear(uint32_t now) const {
        return stable(UltrasonicSensor::Presence::Absent, now);
    }

    Movement update(uint32_t now, const Parking& parking, BarrierServo& barrier,
                    bool explicitOrder) {
        const bool recent = fresh(now);
        const bool absent = recent && candidate_ == UltrasonicSensor::Presence::Absent;
        const bool automatic = parking.state().mode == Parking::Mode::Automatic;
        const bool present = stable(UltrasonicSensor::Presence::Present, now);
        const bool open = barrier.commandedState() == BarrierServo::State::Open;

        if (state_ == State::Closing) {
            if (barrier.moving()) {
                // Reopen an interrupted automatic close even if the mode changed or the lot is full.
                if (recent && candidate_ == UltrasonicSensor::Presence::Present && barrier.open()) {
                    state_ = automatic && !explicitOrder ? State::Opening : State::WaitingForRearm;
                    return Movement::Opening;
                }
                return Movement::None;
            }
            state_ = State::WaitingForVehicle;
        }

        if (explicitOrder || !automatic) {
            // An explicit order or mode change cancels ownership of an automatic cycle.
            if (!open && entranceClear(now)) state_ = State::WaitingForVehicle;
            else if (open || (explicitOrder && present) || ownsOpenCycle())
                state_ = State::WaitingForRearm;
            return Movement::None;
        }

        if (ownsOpenCycle()) {
            if (barrier.moving()) return Movement::None;
            if (!absent) {
                state_ = State::Open;
                return Movement::None;
            }
            if (!barrier.close()) return Movement::None;
            state_ = State::Closing;
            return Movement::Closing;
        }

        if (open) {
            state_ = State::WaitingForRearm;
            return Movement::None;
        }
        if (state_ == State::WaitingForRearm) {
            if (entranceClear(now)) state_ = State::WaitingForVehicle;
            return Movement::None;
        }
        state_ = fresh(now) && candidate_ == UltrasonicSensor::Presence::Present ?
            State::ConfirmingPresence : State::WaitingForVehicle;
        if (!present || barrier.moving() || parking.state().openingBlocked() ||
            !parking.hasConfirmedFreeSlot() || !barrier.open()) return Movement::None;
        state_ = State::Opening;
        return Movement::Opening;
    }

private:
    bool ownsOpenCycle() const {
        return state_ == State::Opening || state_ == State::Open;
    }

    static constexpr uint8_t stableSamples = 3;

    bool fresh(uint32_t now) const {
        return now - sampledAt_ <= SENSOR_INTERVAL_MS + ECHO_TIMEOUT_US / 1000 + 100;
    }
    bool stable(UltrasonicSensor::Presence presence, uint32_t now) const {
        return candidate_ == presence && count_ == stableSamples && fresh(now);
    }

    State state_ = State::WaitingForVehicle;
    UltrasonicSensor::Presence candidate_ = UltrasonicSensor::Presence::Unknown;
    uint8_t count_ = 0;
    uint32_t sampledAt_ = 0;
};
