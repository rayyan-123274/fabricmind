# FabricMind AI — ESP32 Hardware Sensor Node

This folder contains the firmware to connect physical textile loom sensors to the FabricMind AI FastAPI backend (`POST /api/machines/sensor-data`).

## Supported Hardware
1. **ESP32 DevKit v1**
2. **MPU6050** — 3-Axis Accelerometer/Gyroscope (I2C) for vibration RMS measurement
3. **DS18B20** — Waterproof Digital Temperature Sensor (1-Wire) for motor/bearing temperature
4. **ACS712** *(Optional)* — Hall-Effect Current Sensor (Analog) for motor load current

## Wiring Pinout
| Component | Pin | ESP32 GPIO | Notes |
| :--- | :--- | :--- | :--- |
| **MPU6050** | VCC / GND | 3.3V / GND | I2C Vibration Sensor |
| **MPU6050** | SDA / SCL | GPIO 21 / GPIO 22 | Standard ESP32 I2C |
| **DS18B20** | DATA | GPIO 4 | Add 4.7kΩ pull-up resistor to 3.3V |
| **ACS712** *(opt.)* | OUT | GPIO 34 | Use voltage divider if powered by 5V |

## Setup Instructions
1. Open `fabricmind_esp32.ino` in **Arduino IDE** (with ESP32 board support installed).
2. Install required libraries via Library Manager:
   - `OneWire`
   - `DallasTemperature`
   - `ArduinoJson`
3. Update `WIFI_SSID`, `WIFI_PASSWORD`, `SERVER_URL` (your PC's LAN IP, e.g., `http://192.168.1.50:8000/api/machines/sensor-data`), `HARDWARE_API_KEY`, and `MACHINE_ID` (`LOOM-001`, `LOOM-002`, etc.).
4. Flash to ESP32 and open Serial Monitor at `115200` baud.
5. In the FabricMind AI web UI, go to **Settings** and switch to **Real Hardware Mode**, and run the FastAPI server with `--host 0.0.0.0 --port 8000` so the ESP32 can reach it over Wi-Fi.
