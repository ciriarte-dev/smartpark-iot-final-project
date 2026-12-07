#pragma once
#include <cstdint>
#include <string>
constexpr int WIFI_STA=1, WL_CONNECTED=3;
struct FakeWiFi {
    int state=WL_CONNECTED;
    unsigned begins=0;
    std::string ssid, password;
    int status() { return state; }
    void mode(int) {}
    void persistent(bool) {}
    void setAutoReconnect(bool) {}
    void disconnect(bool=false) { state=0; }
    void begin(const char* name, const char* pass) { ++begins; ssid = name; password = pass; }
    uint32_t localIP() { return status() == WL_CONNECTED ? 0x0201a8c0 : 0; }
    uint32_t softAPIP() { return 0x0104a8c0; }
};
inline FakeWiFi WiFi;
inline void configTime(int,int,const char*,const char*) {}
