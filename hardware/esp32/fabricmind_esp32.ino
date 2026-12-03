/*
 * FabricMind AI - ESP32 Textile Loom Sensor Node
 * Sensors:
 *   - MPU6050 (I2C: SDA=GPIO21, SCL=GPIO22) -> Vibration magnitude (mm/s approx RMS)
 *   - DS18B20 (OneWire: GPIO4) -> Bearing / Motor Temperature (°C)
 *   - ACS712 (Analog: GPIO34, optional) -> Motor Current (Amperes)
 *
 * Sends JSON telemetry to FastAPI endpoint:
 *   POST /api/machines/sensor-data
 */

#include <WiFi.h>
#include <HTTPClient.h>
#include <Wire.h>
#include <OneWire.h>
#include <DallasTemperature.h>
#include <ArduinoJson.h>
#include <math.h>

// ===================== CONFIGURATION =====================
const char* WIFI_SSID = "YOUR_WIFI_SSID";
const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";

// Replace with your FastAPI server LAN IP and port
const char* SERVER_URL = "http://192.168.1.100:8000/api/machines/sensor-data";
const char* HARDWARE_API_KEY = "fabricmind-esp32-dev-key";
const char* MACHINE_ID = "LOOM-002";

const unsigned long SEND_INTERVAL_MS = 5000;
const int MAX_RETRIES = 3;

// Pin Definitions
#define ONE_WIRE_BUS 4
#define ACS712_PIN 34
#define MPU6050_ADDR 0x68

// ACS712 Calibration (30A module = 0.066 V/A, 20A = 0.100, 5A = 0.185)
const float ACS_SENSITIVITY = 0.066;
const float ADC_VREF = 3.3;
const float ZERO_CURRENT_V = 1.65;

OneWire oneWire(ONE_WIRE_BUS);
DallasTemperature tempSensors(&oneWire);

unsigned long lastSendTime = 0;

void connectWiFi() {
  if (WiFi.status() == WL_CONNECTED) return;

  Serial.print("Connecting to Wi-Fi");
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < 20) {
    delay(500);
    Serial.print(".");
    attempts++;
  }

  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("\nWi-Fi Connected! IP: " + WiFi.localIP().toString());
  } else {
    Serial.println("\nWi-Fi connection failed. Will retry next cycle.");
  }
}

void initMPU6050() {
  Wire.begin();
  Wire.beginTransmission(MPU6050_ADDR);
  Wire.write(0x6B); // PWR_MGMT_1 register
  Wire.write(0);    // Wake up MPU6050
  Wire.endTransmission(true);
}

float readVibrationRMS() {
  const int samples = 30;
  float sumSq = 0.0;

  for (int i = 0; i < samples; i++) {
    Wire.beginTransmission(MPU6050_ADDR);
    Wire.write(0x3B); // ACCEL_XOUT_H
    Wire.endTransmission(false);
    Wire.requestFrom(MPU6050_ADDR, 6, true);

    if (Wire.available() < 6) {
      return -1.0; // Sensor read failure
    }

    int16_t axRaw = Wire.read() << 8 | Wire.read();
    int16_t ayRaw = Wire.read() << 8 | Wire.read();
    int16_t azRaw = Wire.read() << 8 | Wire.read();

    float ax = axRaw / 16384.0;
    float ay = ayRaw / 16384.0;
    float az = azRaw / 16384.0;

    // Remove ~1g gravity magnitude to isolate dynamic vibration
    float mag = sqrt(ax * ax + ay * ay + az * az);
    float dynamicG = fabs(mag - 1.0);
    // Scale g-deviation to mm/s velocity proxy for industrial threshold mapping
    float mmPerSec = dynamicG * 18.0;
    sumSq += mmPerSec * mmPerSec;
    delay(5);
  }

  return sqrt(sumSq / samples);
}

float readTemperatureC() {
  tempSensors.requestTemperatures();
  float tempC = tempSensors.getTempCByIndex(0);
  if (tempC == DEVICE_DISCONNECTED_C) {
    Serial.println("Warning: DS18B20 disconnected!");
    return -999.0;
  }
  return tempC;
}

float readCurrentAmps() {
  const int samples = 25;
  float sumSq = 0.0;
  for (int i = 0; i < samples; i++) {
    int raw = analogRead(ACS712_PIN);
    float voltage = (raw / 4095.0) * ADC_VREF;
    float current = (voltage - ZERO_CURRENT_V) / ACS_SENSITIVITY;
    sumSq += current * current;
    delay(2);
  }
  return sqrt(sumSq / samples);
}

bool sendTelemetryWithRetry(float temperature, float vibration, float currentAmp) {
  if (WiFi.status() != WL_CONNECTED) {
    connectWiFi();
    if (WiFi.status() != WL_CONNECTED) return false;
  }

  StaticJsonDocument<256> doc;
  doc["machine_id"] = MACHINE_ID;
  doc["temperature"] = round(temperature * 100.0) / 100.0;
  doc["vibration"] = round(vibration * 100.0) / 100.0;
  doc["current_amp"] = round(currentAmp * 100.0) / 100.0;

  String jsonPayload;
  serializeJson(doc, jsonPayload);

  for (int attempt = 1; attempt <= MAX_RETRIES; attempt++) {
    HTTPClient http;
    http.begin(SERVER_URL);
    http.setTimeout(4000);
    http.addHeader("Content-Type", "application/json");
    http.addHeader("X-API-Key", HARDWARE_API_KEY);

    int httpCode = http.POST(jsonPayload);
    if (httpCode >= 200 && httpCode < 300) {
      String response = http.getString();
      Serial.println("Telemetry sent OK [" + String(httpCode) + "]: " + response);
      http.end();
      return true;
    } else {
      Serial.println("Attempt " + String(attempt) + " failed. HTTP Code: " + String(httpCode));
      http.end();
      delay(500 * attempt);
    }
  }
  return false;
}

void setup() {
  Serial.begin(115200);
  delay(500);
  Serial.println("\n=== FabricMind AI ESP32 Sensor Node ===");

  initMPU6050();
  tempSensors.begin();
  analogReadResolution(12);
  connectWiFi();
}

void loop() {
  unsigned long now = millis();
  if (now - lastSendTime >= SEND_INTERVAL_MS) {
    lastSendTime = now;

    float temperature = readTemperatureC();
    float vibration = readVibrationRMS();
    float currentAmp = readCurrentAmps();

    if (temperature < -100.0 || vibration < 0.0) {
      Serial.println("Sensor read error - skipping transmission.");
      return;
    }

    Serial.printf("Read -> Temp: %.2f C | Vib: %.2f mm/s | Current: %.2f A\n",
                  temperature, vibration, currentAmp);

    if (!sendTelemetryWithRetry(temperature, vibration, currentAmp)) {
      Serial.println("Failed to deliver telemetry after retries.");
    }
  }
}
