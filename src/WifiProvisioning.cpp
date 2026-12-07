#include "WifiProvisioning.h"
#include "secrets.h"
#include <WiFi.h>
#include <esp_wifi.h>
#include <cstring>

namespace {
constexpr char profileKey[] = "profile";
constexpr char portalSsid[] = "SmartPark-Config";
constexpr uint32_t joinTimeoutMs = 15000;
constexpr uint32_t retryIntervalMs = 30000;
constexpr unsigned portalTimeoutSeconds = 180;
#ifdef WIFI_CONFIG_AP_PASSWORD
constexpr char portalPassword[] = WIFI_CONFIG_AP_PASSWORD;
#else
constexpr char portalPassword[] = "";
#endif
constexpr bool protectedPortal = sizeof(portalPassword) >= 9 && sizeof(portalPassword) <= 64;
}

void WifiProvisioning::begin() {
    WiFi.persistent(false); // Driver uses RAM. Our confirmed profile is the persistent copy.
    WiFi.mode(WIFI_STA);
    WiFi.setAutoReconnect(false);
    portal_.setDebugOutput(false);
    portal_.setShowPassword(false);
    portal_.setRestorePersistent(false);
    portal_.setConfigPortalBlocking(false);
    portal_.setConfigPortalTimeout(portalTimeoutSeconds);
    portal_.setAPClientCheck(false);
    portal_.setWebPortalClientCheck(false);
    portal_.setSaveConnectTimeout(10);
    portal_.setBreakAfterConfig(false);
    const char* menu[] = {"wifi", "exit"};
    portal_.setMenu(menu, 2);
    portal_.setWebServerCallback([this] {
        // WiFiManager registers its handlers after this callback. Keep RF16 limited to network setup.
        for (const char* route : {"/restart", "/erase", "/update", "/u"}) {
            portal_.server->on(route, [this] { portal_.server->send(403, "text/plain", "Disabled"); });
        }
    });
    portal_.setSaveConfigCallback([this] { saveConnectedProfile(); });

    storageOK_ = preferences_.begin("smartpark-wifi", false);
    if (storageOK_ && preferences_.getBytesLength(profileKey) == sizeof(profile_)) {
        if (preferences_.getBytes(profileKey, &profile_, sizeof(profile_)) != sizeof(profile_))
            profile_ = Profile{};
        profile_.ssid[sizeof(profile_.ssid) - 1] = '\0';
        profile_.password[sizeof(profile_.password) - 1] = '\0';
    }
    if (profile_.ssid[0]) joinSaved(millis());
    else openPortal(millis());
}

bool WifiProvisioning::connected() const {
    return state_ == State::Online && WiFi.status() == WL_CONNECTED;
}

uint32_t WifiProvisioning::localIp() const {
    if (portalActive()) return static_cast<uint32_t>(WiFi.softAPIP());
    return connected() ? static_cast<uint32_t>(WiFi.localIP()) : 0;
}

void WifiProvisioning::joinSaved(uint32_t now) {
    state_ = State::Joining;
    since_ = now;
    WiFi.disconnect();
    WiFi.begin(profile_.ssid, profile_.password);
    Serial.println("WiFi: intentando red guardada");
}

void WifiProvisioning::openPortal(uint32_t now) {
    if (portalActive()) return;
    offered_ = true;
    if (!storageOK_ || !protectedPortal) {
        Serial.println("WiFi: portal no disponible. Verifica NVS y WIFI_CONFIG_AP_PASSWORD local (8-63 caracteres).");
        return;
    }
    WiFi.disconnect();
    savedThisPortal_ = false;
    portal_.startConfigPortal(portalSsid, portalPassword);
    state_ = portal_.getConfigPortalActive() ? State::Portal : State::Offline;
    since_ = now;
    Serial.println(portalActive() ? "WiFi: portal SmartPark-Config activo" : "WiFi: no se pudo iniciar el portal");
}

void WifiProvisioning::resetProfile(uint32_t now) {
    if (!storageOK_ || (preferences_.isKey(profileKey) && !preferences_.remove(profileKey))) {
        Serial.println("WiFi: no se pudo eliminar el perfil");
        return;
    }
    if (portalActive()) portal_.stopConfigPortal();
    state_ = State::Offline;
    profile_ = Profile{};
    WiFi.disconnect();
    openPortal(now);
}

void WifiProvisioning::saveConnectedProfile() {
    wifi_config_t station{};
    if (WiFi.status() != WL_CONNECTED || esp_wifi_get_config(WIFI_IF_STA, &station) != ESP_OK ||
        !station.sta.ssid[0] || static_cast<uint32_t>(WiFi.localIP()) == 0) return;

    Profile candidate;
    std::memcpy(candidate.ssid, station.sta.ssid, sizeof(station.sta.ssid));
    std::memcpy(candidate.password, station.sta.password, sizeof(station.sta.password));
    if (preferences_.putBytes(profileKey, &candidate, sizeof(candidate)) != sizeof(candidate)) {
        Serial.println("WiFi: no se pudo guardar el perfil validado");
        return;
    }
    profile_ = candidate;
    savedThisPortal_ = true;
}

void WifiProvisioning::step(uint32_t now) {
    switch (state_) {
    case State::Portal:
        portal_.process(); // Association and HTTP/DNS work stay on the network task.
        if (portal_.getConfigPortalActive()) return;
        if (!savedThisPortal_ || WiFi.status() != WL_CONNECTED) WiFi.disconnect();
        state_ = savedThisPortal_ && WiFi.status() == WL_CONNECTED ? State::Online : State::Offline;
        if (state_ == State::Online) offered_ = false;
        since_ = millis();
        Serial.println(state_ == State::Online ? "WiFi: perfil validado y guardado" : "WiFi: portal cerrado sin conexion guardada nueva");
        break;
    case State::Online:
        if (!connected()) joinSaved(now);
        break;
    case State::Joining:
        if (WiFi.status() == WL_CONNECTED && static_cast<uint32_t>(WiFi.localIP()) != 0) {
            state_ = State::Online;
            offered_ = false;
        } else if (now - since_ >= joinTimeoutMs) {
            state_ = State::Offline;
            since_ = now;
            WiFi.disconnect();
            if (!offered_) openPortal(now);
        }
        break;
    case State::Offline:
        if (profile_.ssid[0] && now - since_ >= retryIntervalMs) joinSaved(now);
        break;
    }
}
