#pragma once
#include "WiFi.h"
#include <algorithm>
constexpr int WIFI_IF_STA = 0, ESP_OK = 0;
struct wifi_config_t {
    struct { unsigned char ssid[32], password[64]; } sta;
};
inline int esp_wifi_get_config(int, wifi_config_t* config) {
    std::copy_n(WiFi.ssid.begin(), std::min(WiFi.ssid.size(), sizeof(config->sta.ssid)), config->sta.ssid);
    std::copy_n(WiFi.password.begin(), std::min(WiFi.password.size(), sizeof(config->sta.password)), config->sta.password);
    return ESP_OK;
}
