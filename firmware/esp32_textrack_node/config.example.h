#pragma once

// Copy this file to config.h and replace with your local shop-floor credentials.
// config.h is gitignored and never committed.

#define WIFI_SSID        "YOUR_WIFI_SSID"
#define WIFI_PASSWORD    "YOUR_WIFI_PASSWORD"

#define MQTT_BROKER      "192.168.1.100"
#define MQTT_PORT        1883
#define MQTT_TOPIC       "textrack/telemetry"

// Node-RED HTTP ingestion endpoint (matches `POST /capteurs` in flows.json)
#define NODERED_HTTP_URL "http://192.168.1.100:1880/capteurs"

// Pin mapping (ESP32 DevKit v1)
#define PIN_RFID_SS      5
#define PIN_RFID_RST     22
#define PIN_DHT22        4
#define PIN_PIR          27
#define PIN_LDR_ADC      34
#define PIN_PZEM_RX      16
#define PIN_PZEM_TX      17
