#pragma once
#include "WiFi.h"
#include "Arduino.h"
#include <cassert>
#include <functional>
#include <memory>

struct FakePortalServer {
    template<class F> void on(const char*, F) {}
    void send(int, const char*, const char*) {}
};

class WiFiManager {
public:
    enum class Action { None, Accept, Reject, Timeout };
    static inline Action action = Action::None;
    static inline unsigned opened = 0, serviced = 0;
    static inline bool active = false;
    std::unique_ptr<FakePortalServer> server;
    void setDebugOutput(bool enabled) { assert(!enabled); }
    void setShowPassword(bool enabled) { assert(!enabled); }
    void setRestorePersistent(bool enabled) { assert(!enabled); }
    void setConfigPortalBlocking(bool blocking) { assert(!blocking); }
    void setConfigPortalTimeout(unsigned seconds) { assert(seconds == 180); }
    void setAPClientCheck(bool enabled) { assert(!enabled); }
    void setWebPortalClientCheck(bool enabled) { assert(!enabled); }
    void setSaveConnectTimeout(unsigned seconds) { assert(seconds == 10); }
    void setBreakAfterConfig(bool enabled) { assert(!enabled); }
    void setMenu(const char**, unsigned) {}
    void setWebServerCallback(std::function<void()> callback) { configureServer = callback; }
    void setSaveConfigCallback(std::function<void()> callback) { save = callback; }
    bool startConfigPortal(const char*, const char* password) {
        assert(std::string(password).size() >= 8);
        server.reset(new FakePortalServer);
        configureServer();
        active = true;
        ++opened;
        return false; // Nonblocking WiFiManager reports activation separately.
    }
    bool getConfigPortalActive() { return active; }
    bool stopConfigPortal() { active = false; return true; }
    bool process() {
        ++serviced;
        if (action == Action::Accept) {
            WiFi.state = WL_CONNECTED;
            save();
            active = false;
        } else if (action == Action::Reject) WiFi.state = 0;
        else if (action == Action::Timeout) active = false;
        action = Action::None;
        return WiFi.state == WL_CONNECTED;
    }
private:
    std::function<void()> configureServer, save;
};
