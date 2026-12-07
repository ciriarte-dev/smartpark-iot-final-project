#pragma once
#include "BarrierServo.h"
#include "Parking.h"
#include "UltrasonicSensor.h"
// Integracion local: no inicia red en las pruebas del loop.
class AwsIoTManager {
public:
    static inline unsigned wifiConfigs = 0, wifiResets = 0, wifiStatusRequests = 0;
    static inline bool portalActive = false;
    void requestWifiConfiguration(bool reset = false) {
        if (reset) ++wifiResets;
        else ++wifiConfigs;
        portalActive = true;
    }
    void printWifiStatus() { ++wifiStatusRequests; }
    static inline bool configureAutomatic = false;
    static inline unsigned automaticMotions = 0;
    bool begin(Parking&) { return true; }
    bool applyPending(BarrierServo&, Parking& parking, bool, bool) {
        if (configureAutomatic) {
            parking.configure(Parking::Mode::Automatic, IR_DEBOUNCE_DEFAULT_MS);
            configureAutomatic = false;
        }
        return false;
    }
    void noteAutomaticMotion() { ++automaticMotions; }
    void tick(const BarrierServo&, const UltrasonicSensor&, const Parking&) {}
    void noteSerialCommand(bool, bool, bool = true, bool = false) {}
    void observeBarrier(const BarrierServo&) {}
    void printStatus() {}
};
