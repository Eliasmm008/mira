# 🏫 MIRA — Modular Intelligent Room Assistant

<p align="center">
  <strong>Transforming ordinary classrooms into smart, healthy learning environments</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Platform-Raspberry%20Pi%205-red" alt="Raspberry Pi 5">
  <img src="https://img.shields.io/badge/AI-Intel%20OpenVINO-blue" alt="OpenVINO">
  <img src="https://img.shields.io/badge/LLM-GPT--5%20nano-green" alt="GPT-5 nano">
  <img src="https://img.shields.io/badge/License-MIT-yellow" alt="License">
</p>

---

## 🎯 What is MIRA?

MIRA is a smart educational assistant that combines **physical IoT devices with AI** to care for students and support teachers. Unlike software-only solutions, MIRA monitors the real classroom environment and provides instant interaction tools.

### Key Features

- **🌬️ Air Quality Monitoring** — Real-time CO₂, temperature, and humidity tracking via ESP32-S3 + SCD41 sensor
- **🗣️ Voice Assistant** — Ask questions, get spoken answers powered by GPT-5 nano (2-3 second response)
- **📊 Instant Polling** — BBC micro:bit devices for student voting with live results
- **👁️ Hand Detection** — Computer vision with Intel OpenVINO detects raised hands (runs locally, no cloud!)
- **📱 Unified Dashboard** — All data in one web interface accessible from any device

## 🏗️ Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                     CLOUD (OpenAI API)                        │
│   Whisper (STT)  ←→  GPT-5 nano (Chat)  ←→  TTS (Voice)     │
└───────────────────────────┬──────────────────────────────────┘
                            │ HTTPS
┌───────────────────────────┼──────────────────────────────────┐
│              RASPBERRY PI 5 (2GB)                             │
│                           │                                   │
│   ┌───────────┐  ┌───────┴───────┐  ┌───────────┐            │
│   │ OpenVINO  │  │  MIRA Core    │  │  FastAPI   │            │
│   │ (CV)      │  │  (Python)     │  │  (Web+WS)  │            │
│   └─────┬─────┘  └───────┬───────┘  └─────┬─────┘            │
│         │                │                 │                  │
│   Logitech C270    MQTT Broker        Dashboard               │
│   (Video+Mic)      (Mosquitto)       (Browser)               │
└──────────┬───────────────┬──────────────────────────────────┘
           │               │ MQTT
    ┌──────┴──────┐  ┌─────┴──────────────────────────────┐
    │  ESP32-S3   │  │         MICRO:BIT MESH              │
    │  SCD41 CO₂  │  │  Gateway ←── Student 1..N (A/B)    │
    └─────────────┘  └────────────────────────────────────┘
```

## 💰 Hardware Cost

| Component | Model | Price |
|-----------|-------|-------|
| Central Hub | Raspberry Pi 5 (2GB) | ~$50 |
| Camera + Mic | Logitech C270 HD | ~$25 |
| IoT Sensor Node | ESP32-S3 DevKit | ~$8 |
| CO₂ Sensor | SCD41 | ~$45 |
| Student Devices | BBC micro:bit v2 (×N) | ~$18 each |
| **Total (+ 1 micro:bit)** | | **~$146** |

OpenAI API (GPT-5 nano): ~$3-5/month for active classroom use.

## 📁 Project Structure

```
mira/
├── core/                   # Core logic
│   ├── config.py           # Configuration & environment
│   ├── openai_client.py    # Whisper + GPT-5 nano + TTS
│   └── mqtt_handler.py     # MQTT message routing
│
├── vision/                 # Computer vision
│   ├── camera.py           # Logitech C270 capture (V4L2)
│   ├── hand_detector.py    # OpenVINO hand raise detection
│   └── models/             # OpenVINO model files (.xml/.bin)
│
├── sensors/                # Environmental monitoring
│   ├── air_quality.py      # CO₂ data processing
│   └── alerts.py           # Threshold alerts
│
├── microbit/               # Student interaction
│   ├── gateway.py          # Gateway micro:bit (USB Serial → Pi)
│   ├── gateway_device.py   # MicroPython code for gateway micro:bit
│   └── student_device.py   # MicroPython code for student micro:bit
│
├── web/                    # Dashboard
│   ├── app.py              # FastAPI server + WebSocket
│   ├── static/
│   │   ├── dashboard.js    # Frontend logic
│   │   └── styles.css      # Dashboard styling
│   └── templates/
│       └── index.html      # Main dashboard page
│
├── esp32/                  # ESP32-S3 firmware
│   ├── sensor_node.py      # MicroPython: SCD41 → MQTT
│   ├── sensor_emulator.py  # Fallback: emulated CO₂ data
│   └── led_controller.py   # RGB LED alerts
│
├── scripts/
│   ├── run_demo.sh         # Start all services
│   └── stop_demo.sh        # Stop all services
│
├── docs/
│   ├── ARCHITECTURE.md     # Detailed architecture
│   └── DEMO_SCENARIO.md    # 5-minute demo script
│
├── requirements.txt
├── .env.example
├── .gitignore
├── LICENSE
└── README.md
```

## 🚀 Quick Start

### Prerequisites

- Raspberry Pi 5 (2GB) with Debian 13 / RPi OS (64-bit)
- Python 3.11+
- OpenAI API key

### Installation

```bash
# Clone repository
git clone https://github.com/YOUR_USERNAME/mira.git
cd mira

# Install system dependencies
sudo apt update
sudo apt install -y mosquitto mosquitto-clients python3-pip python3-venv ffmpeg alsa-utils

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install Python dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
nano .env  # Add your OpenAI API key

# Download OpenVINO model
omz_downloader --name person-detection-retail-0013 -o vision/models/
```

### Running

```bash
# Start all services
chmod +x scripts/run_demo.sh
./scripts/run_demo.sh

# Open dashboard
# Navigate to http://<pi-ip>:8000 in browser
```

### Flashing Devices

**ESP32-S3** — Flash `esp32/sensor_node.py` via Thonny or mpremote

**micro:bit Gateway** — Flash `microbit/gateway_device.py` via https://python.microbit.org

**micro:bit Students** — Flash `microbit/student_device.py` (set unique STUDENT_ID per device)

## 🛠️ Technologies

| Layer | Technology |
|-------|-----------|
| Central Hub | Raspberry Pi 5, Python 3.11 |
| Web Server | FastAPI, Uvicorn, WebSocket |
| Messaging | MQTT (Mosquitto) |
| Computer Vision | Intel OpenVINO, OpenCV |
| Voice AI | OpenAI Whisper, GPT-5 nano, TTS |
| IoT Sensors | ESP32-S3, MicroPython |
| Student Devices | BBC micro:bit v2, MicroPython |
| Frontend | HTML5, CSS3, JavaScript, Chart.js |

## 🏆 MoldSEF 2026

MIRA was developed for MoldSEF 2026, demonstrating how affordable AI + IoT can transform education in any school worldwide.

## 📄 License

This project is licensed under the MIT License — see [LICENSE](LICENSE) for details.

---

<p align="center">
  <strong>MIRA — Every student heard, every classroom healthy, every teacher empowered.</strong>
</p>
