#pragma once
// Change these values for your own Wi-Fi and unique MQTT namespace.
// Wokwi uses Wokwi-GUEST with an empty password.
#define WIFI_SSID "Wokwi-GUEST"
#define WIFI_PASSWORD ""
#define MQTT_BROKER "broker.emqx.io"
#define MQTT_PORT 1883
#define DEVICE_ID "bai1_vn"
#define BASE_TOPIC "iot_lab8/smart_env/bai1_vn"

// Lab 7 mapping retained: V0 temperature, V1 humidity, V3 LED, V5 online.
#define LED_PIN 2
#define BUTTON_PIN 18
#define DHT_PIN 15

constexpr unsigned long BUTTON_DEBOUNCE_MS = 50;
constexpr unsigned long SENSOR_INTERVAL_MS = 2000;
constexpr unsigned long WIFI_RETRY_MS = 10000;
constexpr unsigned long MQTT_RETRY_MS = 5000;
constexpr unsigned long PUBLISH_RETRY_MS = 500;
constexpr float TEMP_DEADBAND_C = 0.5f;
constexpr float HUM_DEADBAND_PERCENT = 1.0f;
