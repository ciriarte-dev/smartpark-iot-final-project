#pragma once
#include <Arduino.h>
#include <Preferences.h>
#include <WiFiManager.h>

// Called only by the network task. The loop reads status through AwsIoTManager's queue.
class WifiProvisioning {
public:
    void begin();
    void step(uint32_t now);
    void openPortal(uint32_t now);
    void resetProfile(uint32_t now);
    bool portalActive() const { return state_ == State::Portal; }
    bool connected() const;
    uint32_t localIp() const;
private:
    enum class State { Offline, Joining, Online, Portal };
    struct Profile {
        char ssid[33]{};
        char password[65]{};
    };
    void joinSaved(uint32_t now);
    void saveConnectedProfile();

    WiFiManager portal_;
    Preferences preferences_;
    Profile profile_;
    State state_ = State::Offline;
    uint32_t since_ = 0;
    bool storageOK_ = false;
    bool offered_ = false;
    bool savedThisPortal_ = false;
};
