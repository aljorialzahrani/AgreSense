# AgriSense: IoT Soil-Monitoring & Automated Irrigation System

**Please note:** This project was developed by students solely for academic and coursework simulation purposes.

## Overview

AgriSense is an IoT-based soil monitoring and automated irrigation system developed for an Internet of Things course at Princess Nourah bint Abdulrahman University (PNU). Built on a Raspberry Pi 4, the system tracks soil moisture, temperature, light intensity, and water tank levels in real time, automates watering via a relay-controlled water pump, and sends status updates and threshold alerts through a Telegram bot.

## System Architecture

### Hardware Components
- **Controller:** Raspberry Pi 4
- **Analog-to-Digital Converter:** PCF8591 ADC (I2C: SDA/SCL)
- **Sensors:**
  - Soil Moisture Sensor (FC-28) — Analog Channel 0
  - Water Level Sensor — Analog Channel 2
  - Photoresistor / LDR (Light Intensity) — Analog Channel 3
  - DHT22 (Temperature) — Digital GPIO 27
- **Actuators & Power:** 5V Relay Module (GPIO 22), Mini DC 5V Water Pump, External 5V Power Supply

### IoT Communication Stack
- **Physical / Data Link:** I2C (analog sensor acquisition) and GPIO (digital sensor reading and relay control)
- **Network / Transport:** Wi-Fi and TCP
- **Application:** HTTPS via the Telegram Bot API (`/start`, `/link`, `/status` commands and automated alerts)

## Software Logic & Signal Processing

- **Moving Average Filter:** Averages 10 consecutive readings per cycle to reduce analog sensor noise.
- **Calibration:** Converts raw ADC readings into normalized percentage scales (`0%–100%`) for soil moisture and light intensity.
- **Threshold Automation:**
  - **Soil Moisture (`<= 30%`):** Activates the water pump automatically and sends an alert.
  - **Light Intensity (`>= 80%`):** Sends a high-light warning.
  - **Temperature (`>= 35°C`):** Sends a high-temperature warning.
  - **Water Tank (`< 20` raw threshold):** Marks the tank as empty and notifies the user to refill.
- **Alert Deduplication:** Uses state flags (`send_once` / `reset_warning`) to send one notification per event and prevent repeated alerts.
