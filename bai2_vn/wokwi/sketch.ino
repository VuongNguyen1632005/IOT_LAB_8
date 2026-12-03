#include <WiFi.h>
#include <PubSubClient.h>
#include <DHT.h>
#include <math.h>
#include "config.h"

// Lab 8: the GPIO state is authoritative; MQTT /set is only a request.
DHT dht(DHT_PIN, DHT22);
WiFiClient wifiClient;
PubSubClient mqtt(wifiClient);

bool ledState = false;
bool stateDirty = true;
bool sensorDirty = false;
bool sensorValid = false;
float temperatureValue = NAN;
float humidityValue = NAN;
float lastTemperatureSent = NAN;
float lastHumiditySent = NAN;

bool rawButton = HIGH;
bool stableButton = HIGH;
unsigned long buttonChangedAt = 0;
unsigned long lastWifiAttempt = 0;
unsigned long lastMqttAttempt = 0;
unsigned long lastSensorRead = 0;
unsigned long lastPublishAttempt = 0;
bool wifiWasConnected = false;
bool wifiAttempted = false;
bool mqttAttempted = false;
bool networkEnabled = true;

String topic(const char *suffix) {
  return String(BASE_TOPIC) + suffix;
}

bool publishState() {
  const String stateTopic = topic("/v3/state");
  const bool ok = mqtt.publish(stateTopic.c_str(), ledState ? "1" : "0", true);
  if (ok) {
    stateDirty = false;
    Serial.printf("[TX state] t=%lu V3=%d\n", millis(), ledState ? 1 : 0);
  }
  return ok;
}

void setLed(bool on, const char *source) {
  const bool changed = ledState != on;
  ledState = on;
  digitalWrite(LED_PIN, on ? HIGH : LOW);
  // Even an unchanged App command gets an acknowledgement for latency testing.
  stateDirty = true;
  Serial.printf("[LED] t=%lu source=%s state=%d changed=%d\n",
                millis(), source, on ? 1 : 0, changed ? 1 : 0);
  if (mqtt.connected()) publishState();
}

void onMqttMessage(char *receivedTopic, byte *payload, unsigned int length) {
  if (String(receivedTopic) != topic("/v3/set")) return;
  // Strict parsing prevents malformed payloads from silently turning the LED off.
  if (length != 1 || (payload[0] != '0' && payload[0] != '1')) {
    Serial.println("[RX] Invalid V3 command (use 0 or 1)");
    return;
  }
  Serial.printf("[RX command] t=%lu V3=%c\n", millis(), payload[0]);
  setLed(payload[0] == '1', "app");
}

void serviceButton(unsigned long now) {
  const bool reading = digitalRead(BUTTON_PIN);
  if (reading != rawButton) {
    rawButton = reading;
    buttonChangedAt = now;
  }
  if (now - buttonChangedAt >= BUTTON_DEBOUNCE_MS && reading != stableButton) {
    stableButton = reading;
    if (stableButton == LOW) setLed(!ledState, "physical button");
  }
}

void serviceSensor(unsigned long now) {
  if (now - lastSensorRead < SENSOR_INTERVAL_MS) return;
  lastSensorRead = now;
  const float t = dht.readTemperature();
  const float h = dht.readHumidity();
  if (isnan(t) || isnan(h)) {
    Serial.println("[DHT22] Read failed; previous valid reading kept");
    return;
  }
  temperatureValue = t;
  humidityValue = h;
  sensorValid = true;
  if (isnan(lastTemperatureSent) ||
      fabsf(t - lastTemperatureSent) >= TEMP_DEADBAND_C ||
      fabsf(h - lastHumiditySent) >= HUM_DEADBAND_PERCENT) {
    sensorDirty = true;
  }
}

void serviceSerial() {
  while (Serial.available()) {
    const char command = Serial.read();
    if (command == 'x' && networkEnabled) {
      // Wokwi fault injection: emulate a Wi-Fi outage while GPIO stays active.
      if (mqtt.connected()) {
        const String statusTopic = topic("/v5");
        mqtt.publish(statusTopic.c_str(), "Offline", true);
        mqtt.disconnect();
      }
      networkEnabled = false;
      WiFi.disconnect();
      wifiWasConnected = false;
      Serial.printf("[TEST] t=%lu network disabled; press r to restore\n", millis());
    } else if (command == 'r' && !networkEnabled) {
      networkEnabled = true;
      wifiAttempted = false;
      mqttAttempted = false;
      Serial.printf("[TEST] t=%lu network restored\n", millis());
    }
  }
}

void serviceWiFi(unsigned long now) {
  if (!networkEnabled) return;
  if (WiFi.status() == WL_CONNECTED) {
    if (!wifiWasConnected) {
      wifiWasConnected = true;
      Serial.printf("[WiFi] t=%lu connected IP=%s\n", now,
                    WiFi.localIP().toString().c_str());
    }
    return;
  }
  if (wifiWasConnected) {
    wifiWasConnected = false;
    mqtt.disconnect();
    Serial.printf("[WiFi] t=%lu disconnected\n", now);
  }
  if (wifiAttempted && now - lastWifiAttempt < WIFI_RETRY_MS) return;
  wifiAttempted = true;
  lastWifiAttempt = now;
  Serial.printf("[WiFi] t=%lu reconnecting\n", now);
  if (String(WIFI_SSID) == "Wokwi-GUEST") {
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD, 6);
  } else {
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  }
}

void serviceMqtt(unsigned long now) {
  if (!networkEnabled) return;
  if (WiFi.status() != WL_CONNECTED) return;
  if (mqtt.connected()) {
    mqtt.loop();
    return;
  }
  if (mqttAttempted && now - lastMqttAttempt < MQTT_RETRY_MS) return;
  mqttAttempted = true;
  lastMqttAttempt = now;
  const String clientId = String("lab8-") + DEVICE_ID + "-" +
                          String((uint32_t)ESP.getEfuseMac(), HEX);
  const String willTopic = topic("/v5");
  Serial.printf("[MQTT] t=%lu connecting\n", millis());
  if (!mqtt.connect(clientId.c_str(), nullptr, nullptr,
                    willTopic.c_str(), 1, true, "Offline")) {
    Serial.printf("[MQTT] failed rc=%d\n", mqtt.state());
    return;
  }
  const String setTopic = topic("/v3/set");
  if (!mqtt.subscribe(setTopic.c_str(), 1)) {
    mqtt.disconnect();
    Serial.println("[MQTT] subscribe failed");
    return;
  }
  mqtt.publish(willTopic.c_str(), "Online", true);
  // On every boot and reconnect, overwrite retained dashboard state with GPIO truth.
  stateDirty = true;
  sensorDirty = sensorValid;
  lastTemperatureSent = NAN;
  lastHumiditySent = NAN;
  Serial.printf("[MQTT] t=%lu connected; syncing GPIO and sensor\n", millis());
}

void servicePublish(unsigned long now) {
  if (!mqtt.connected() || now - lastPublishAttempt < PUBLISH_RETRY_MS) return;
  if (!stateDirty && !sensorDirty) return;
  lastPublishAttempt = now;
  if (stateDirty && !publishState()) return;
  if (sensorDirty && sensorValid) {
    const String tempTopic = topic("/v0");
    const String humTopic = topic("/v1");
    const String temp = String(temperatureValue, 1);
    const String hum = String(humidityValue, 1);
    const bool tempOk = mqtt.publish(tempTopic.c_str(), temp.c_str(), true);
    const bool humOk = mqtt.publish(humTopic.c_str(), hum.c_str(), true);
    if (tempOk && humOk) {
      sensorDirty = false;
      lastTemperatureSent = temperatureValue;
      lastHumiditySent = humidityValue;
      Serial.printf("[TX sensor] t=%lu V0=%.1f V1=%.1f\n", millis(),
                    temperatureValue, humidityValue);
    }
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW);
  pinMode(BUTTON_PIN, INPUT_PULLUP);
  rawButton = stableButton = digitalRead(BUTTON_PIN);
  dht.begin();
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(false);
  mqtt.setServer(MQTT_BROKER, MQTT_PORT);
  mqtt.setCallback(onMqttMessage);
  mqtt.setSocketTimeout(1); // bound each broker attempt to about one second
  mqtt.setKeepAlive(15);
  Serial.printf("Lab 8 device=%s topic=%s\n", DEVICE_ID, BASE_TOPIC);
  serviceWiFi(millis());
}

void loop() {
  const unsigned long now = millis();
  serviceSerial();
  serviceButton(now);
  serviceSensor(now);
  serviceWiFi(now);
  serviceMqtt(now);
  servicePublish(now);
}
