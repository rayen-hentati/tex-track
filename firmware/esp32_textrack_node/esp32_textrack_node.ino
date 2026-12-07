/*
 * TexTrack — ESP32 Edge Acquisition Node
 * Sensors: MFRC522 (RFID), PZEM-004T (AC Power/Energy), DHT22 (Temp/Humidity), PIR (Motion), LDR (Light)
 * Outputs: JSON telemetry matching Node-RED `POST /capteurs` & MQTT `textrack/telemetry`
 */

#include <WiFi.h>
#include <HTTPClient.h>
#include <PubSubClient.h>
#include <SPI.h>
#include <MFRC522.h>
#include <DHT.h>
#include <PZEM004Tv30.h>
#include <ArduinoJson.h>

#include "config.h"

#define DHTTYPE DHT22

WiFiClient wifiClient;
PubSubClient mqttClient(wifiClient);
MFRC522 rfid(PIN_RFID_SS, PIN_RFID_RST);
DHT dht(PIN_DHT22, DHTTYPE);
PZEM004Tv30 pzem(Serial2, PIN_PZEM_RX, PIN_PZEM_TX);

unsigned long lastPublishMs = 0;
const unsigned long PUBLISH_INTERVAL_MS = 2000;
String lastRfidUid = "";

void ensureWiFi() {
    if (WiFi.status() == WL_CONNECTED) return;
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
    unsigned long start = millis();
    while (WiFi.status() != WL_CONNECTED && millis() - start < 10000) {
        delay(250);
    }
}

void ensureMqtt() {
    if (mqttClient.connected() || WiFi.status() != WL_CONNECTED) return;
    mqttClient.setServer(MQTT_BROKER, MQTT_PORT);
    mqttClient.connect("textrack-esp32-node");
}

String pollRfidUid() {
    if (!rfid.PICC_IsNewCardPresent() || !rfid.PICC_ReadCardSerial()) {
        return "";
    }
    String uid;
    for (byte i = 0; i < rfid.uid.size; i++) {
        if (rfid.uid.uidByte[i] < 0x10) uid += "0";
        uid += String(rfid.uid.uidByte[i], HEX);
    }
    uid.toLowerCase();
    rfid.PICC_HaltA();
    rfid.PCD_StopCrypto1();
    return uid;
}

void publishTelemetry(const String& uid) {
    float temp = dht.readTemperature();
    float hum = dht.readHumidity();
    float power = pzem.power();
    int ldrRaw = analogRead(PIN_LDR_ADC);
    int pirState = digitalRead(PIN_PIR);

    StaticJsonDocument<256> doc;
    doc["node_id"] = "esp32-line-01";
    doc["ldr"] = ldrRaw;
    doc["pir"] = pirState;
    if (!isnan(temp)) doc["temp"] = roundf(temp * 10.0f) / 10.0f;
    if (!isnan(hum)) doc["hum"] = roundf(hum * 10.0f) / 10.0f;
    if (!isnan(power)) doc["power_w"] = roundf(power * 10.0f) / 10.0f;
    if (uid.length() > 0) doc["rfid"] = uid;

    String payload;
    serializeJson(doc, payload);

    if (mqttClient.connected()) {
        mqttClient.publish(MQTT_TOPIC, payload.c_str());
    }

    if (WiFi.status() == WL_CONNECTED) {
        HTTPClient http;
        http.begin(NODERED_HTTP_URL);
        http.addHeader("Content-Type", "application/json");
        http.POST(payload);
        http.end();
    }
}

void setup() {
    Serial.begin(115200);
    SPI.begin();
    rfid.PCD_Init();
    dht.begin();
    pinMode(PIN_PIR, INPUT);
    ensureWiFi();
    ensureMqtt();
}

void loop() {
    ensureWiFi();
    ensureMqtt();
    mqttClient.loop();

    String uid = pollRfidUid();
    if (uid.length() > 0 && uid != lastRfidUid) {
        lastRfidUid = uid;
        publishTelemetry(uid);
        lastPublishMs = millis();
        return;
    }

    if (millis() - lastPublishMs >= PUBLISH_INTERVAL_MS) {
        lastPublishMs = millis();
        publishTelemetry("");
    }
}
