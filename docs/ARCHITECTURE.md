# MIRA v2.0 — Обновлённая архитектура

## Изменения в конфигурации

| Было | Стало |
|------|-------|
| Raspberry Pi 5 8GB | Raspberry Pi 5 **2GB** |
| Локальная LLM (Llama 3.2 3B) | **OpenAI API** (GPT-5 nano) |
| Pi Camera / OV2640 | **Logitech C270 HD** (USB) |
| Локальный Whisper | **OpenAI Whisper API** |

---

## Системная архитектура v2.0

```
┌─────────────────────────────────────────────────────────────────┐
│                        ОБЛАКО (OpenAI API)                      │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐              │
│  │ Whisper API │  │ GPT-5 nano  │  │   TTS API   │              │
│  │   (STT)     │  │   (Chat)    │  │  (Озвучка)  │              │
│  └──────▲──────┘  └──────▲──────┘  └──────▲──────┘              │
└─────────┼────────────────┼────────────────┼─────────────────────┘
          │                │                │
          │ HTTPS          │ HTTPS          │ HTTPS
          │                │                │
┌─────────┼────────────────┼────────────────┼─────────────────────┐
│         │    RASPBERRY PI 5 (2GB)         │                     │
│         │                │                │                     │
│  ┌──────┴────────────────┴────────────────┴──────┐              │
│  │              MIRA Core (Python)               │              │
│  │  ┌─────────┐ ┌─────────┐ ┌─────────┐          │              │
│  │  │ OpenAI  │ │  MQTT   │ │ FastAPI │          │              │
│  │  │ Client  │ │ Broker  │ │  (API)  │          │              │
│  │  └─────────┘ └────┬────┘ └────┬────┘          │              │
│  │                   │           │               │              │
│  │  ┌─────────┐ ┌────┴────┐ ┌────┴────┐          │              │
│  │  │ OpenVINO│ │ Sensors │ │   Web   │          │              │
│  │  │ (CV)    │ │ Handler │ │Dashboard│          │              │
│  │  └────▲────┘ └─────────┘ └─────────┘          │              │
│  └───────┼───────────────────────────────────────┘              │
│          │                                                      │
│   ┌──────┴──────┐    ┌──────────┐                               │
│   │ Logitech    │    │   USB    │                               │
│   │ C270 HD     │    │   Mic    │                               │
│   │ (V4L2)      │    │ (ALSA)   │                               │
│   └─────────────┘    └──────────┘                               │
└─────────────────────────────────────────────────────────────────┘
          │ MQTT                              │ MQTT
          ▼                                   ▼
┌─────────────────────┐           ┌─────────────────────┐
│     ESP32-S3 #1     │           │     ESP32-S3 #2     │
│  ┌───────────────┐  │           │  ┌───────────────┐  │
│  │ SCD40/41 CO₂  │  │           │  │    RGB LED    │  │
│  │ Temp/Humidity │  │           │  │   (Alerts)    │  │
│  └───────────────┘  │           │  └───────────────┘  │
└─────────────────────┘           └─────────────────────┘
                    │ Radio (2.4GHz)
                    ▼
┌─────────────────────────────────────────────────────────────────┐
│                     MICRO:BIT MESH                              │
│  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐            │
│  │ Gateway │  │Student 1│  │Student 2│  │Student N│            │
│  │(USB→Pi) │  │ A/B/A+B │  │ A/B/A+B │  │ A/B/A+B │            │
│  └─────────┘  └─────────┘  └─────────┘  └─────────┘            │
└─────────────────────────────────────────────────────────────────┘
```

---

## Компоненты и стоимость

| Компонент | Модель | Цена | Назначение |
|-----------|--------|------|------------|
| Центральный сервер | Raspberry Pi 5 2GB | ~$50 | Координация, веб-сервер, CV |
| Камера | Logitech C270 HD | ~$25 | Детекция поднятых рук |
| Микрофон | USB (любой) | ~$10 | Голосовой ввод |
| IoT-узел | ESP32-S3 DevKit | ~$8 | Сбор данных с датчиков |
| CO₂ датчик | SCD41 | ~$45 | Качество воздуха |
| Ученические устройства | BBC micro:bit v2 | ~$18/шт | Голосование, интерактив |
| | | **~$156** | (+ 1 micro:bit) |

**OpenAI API (GPT-5 nano)**: ~$3-5/месяц при активном использовании в классе (на 35% дешевле GPT-4o-mini!)

---

## Потоки данных

### 1. Голосовой ассистент

```
Ученик говорит → USB Mic → Pi записывает WAV
    → OpenAI Whisper API (транскрипция)
    → GPT-5 nano (генерация ответа)
    → OpenAI TTS API (озвучка)
    → Pi воспроизводит через динамик
```

**Задержка**: ~2-3 секунды (сеть + API)

### 2. Детекция поднятых рук

```
Logitech C270 → V4L2 → OpenCV
    → MobileNet-SSD (OpenVINO, локально!)
    → Координаты рук → WebSocket → Dashboard
```

**Работает ПОЛНОСТЬЮ ОФЛАЙН** — OpenVINO на 2GB RAM справится!

### 3. Мониторинг воздуха

```
SCD41 → I2C → ESP32-S3 → MQTT → Pi
    → Dashboard (графики)
    → Alerts (если CO₂ > 1000 ppm)
```

### 4. Голосование micro:bit

```
Ученик нажимает A/B → Radio → Gateway micro:bit
    → Serial USB → Pi → MQTT → Dashboard
```

---

## Структура проекта

```
mira/
├── core/
│   ├── __init__.py
│   ├── config.py              # OpenAI ключ, MQTT настройки
│   ├── openai_client.py       # Whisper + GPT + TTS
│   └── mqtt_handler.py        # Обработка сообщений
│
├── vision/
│   ├── __init__.py
│   ├── camera.py              # V4L2 захват с C270
│   ├── hand_detector.py       # OpenVINO детекция
│   └── models/
│       └── mobilenet-ssd.xml  # Модель для OpenVINO
│
├── sensors/
│   ├── air_quality.py         # Обработка данных CO₂
│   └── alerts.py              # Логика оповещений
│
├── microbit/
│   ├── gateway.py             # Чтение с USB micro:bit
│   └── student_device.py      # Код для micro:bit учеников
│
├── web/
│   ├── app.py                 # FastAPI сервер
│   ├── static/
│   │   ├── dashboard.js       # Интерактивный дашборд
│   │   └── styles.css
│   └── templates/
│       └── index.html
│
├── esp32/
│   ├── sensor_node.py         # MicroPython для ESP32
│   └── led_controller.py      # RGB оповещения
│
├── requirements.txt
├── docker-compose.yml         # Mosquitto + Redis
└── README.md
```

---

## Ключевые файлы

### config.py

```python
import os
from dataclasses import dataclass

@dataclass
class Config:
    # OpenAI
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL: str = "gpt-5-nano"  # Fastest & cheapest GPT-5 model
    WHISPER_MODEL: str = "whisper-1"
    TTS_MODEL: str = "tts-1"
    TTS_VOICE: str = "nova"  # alloy, echo, fable, onyx, nova, shimmer
    
    # MQTT
    MQTT_BROKER: str = "localhost"
    MQTT_PORT: int = 1883
    
    # Topics
    TOPIC_CO2: str = "mira/sensors/co2"
    TOPIC_VOTES: str = "mira/classroom/votes"
    TOPIC_HANDS: str = "mira/classroom/hands"
    TOPIC_ALERTS: str = "mira/alerts"
    
    # Thresholds
    CO2_WARNING: int = 1000   # ppm
    CO2_CRITICAL: int = 1500  # ppm
    
    # Camera
    CAMERA_ID: int = 0
    CAMERA_WIDTH: int = 1280
    CAMERA_HEIGHT: int = 720

config = Config()
```

### openai_client.py

```python
import openai
from pathlib import Path
import tempfile
from .config import config

client = openai.OpenAI(api_key=config.OPENAI_API_KEY)

async def transcribe_audio(audio_path: str) -> str:
    """Транскрибация через Whisper API"""
    with open(audio_path, "rb") as audio_file:
        transcript = client.audio.transcriptions.create(
            model=config.WHISPER_MODEL,
            file=audio_file,
            language="ru"  # или "en", "ro"
        )
    return transcript.text

async def get_response(question: str, context: str = "") -> str:
    """Получение ответа от GPT-5 nano"""
    system_prompt = """Ты — MIRA, умный помощник в классе. 
    Отвечай кратко и понятно для школьников.
    Если вопрос об учёбе — помогай разобраться, не давая готовых ответов."""
    
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": question}
    ]
    
    response = client.chat.completions.create(
        model=config.OPENAI_MODEL,
        messages=messages,
        max_tokens=300,
        temperature=0.7
    )
    return response.choices[0].message.content

async def text_to_speech(text: str) -> bytes:
    """Озвучка через TTS API"""
    response = client.audio.speech.create(
        model=config.TTS_MODEL,
        voice=config.TTS_VOICE,
        input=text
    )
    return response.content

# Полный цикл: вопрос → ответ → озвучка
async def voice_assistant(audio_path: str) -> str:
    """Голосовой ассистент: аудио → текст → ответ → аудио"""
    # 1. Транскрибация
    question = await transcribe_audio(audio_path)
    print(f"Вопрос: {question}")
    
    # 2. Генерация ответа
    answer = await get_response(question)
    print(f"Ответ: {answer}")
    
    # 3. Озвучка
    audio_bytes = await text_to_speech(answer)
    
    # 4. Сохранение и воспроизведение
    output_path = tempfile.mktemp(suffix=".mp3")
    with open(output_path, "wb") as f:
        f.write(audio_bytes)
    
    return output_path
```

### camera.py (для Logitech C270)

```python
import cv2
import numpy as np
from .config import config

class Camera:
    def __init__(self):
        self.cap = cv2.VideoCapture(config.CAMERA_ID)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.CAMERA_WIDTH)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.CAMERA_HEIGHT)
        self.cap.set(cv2.CAP_PROP_FPS, 30)
        
        if not self.cap.isOpened():
            raise RuntimeError("Cannot open camera")
    
    def read(self) -> np.ndarray:
        ret, frame = self.cap.read()
        if not ret:
            raise RuntimeError("Cannot read frame")
        return frame
    
    def release(self):
        self.cap.release()
    
    def __enter__(self):
        return self
    
    def __exit__(self, *args):
        self.release()

# Использование
if __name__ == "__main__":
    with Camera() as cam:
        while True:
            frame = cam.read()
            cv2.imshow("MIRA Camera", frame)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
    cv2.destroyAllWindows()
```

### hand_detector.py (OpenVINO)

```python
import cv2
import numpy as np
from openvino.runtime import Core

class HandDetector:
    def __init__(self, model_path: str = "models/mobilenet-ssd.xml"):
        self.core = Core()
        self.model = self.core.read_model(model_path)
        self.compiled = self.core.compile_model(self.model, "CPU")
        self.input_layer = self.compiled.input(0)
        self.output_layer = self.compiled.output(0)
        
        # person class = 15 в COCO
        self.person_class = 15
        self.confidence_threshold = 0.5
    
    def detect(self, frame: np.ndarray) -> list:
        """Детекция людей с поднятыми руками"""
        # Препроцессинг
        blob = cv2.dnn.blobFromImage(
            frame, 
            size=(300, 300),
            mean=(127.5, 127.5, 127.5),
            scalefactor=1/127.5,
            swapRB=True
        )
        
        # Инференс
        results = self.compiled([blob])[self.output_layer]
        
        detections = []
        h, w = frame.shape[:2]
        
        for detection in results[0][0]:
            confidence = detection[2]
            class_id = int(detection[1])
            
            if confidence > self.confidence_threshold and class_id == self.person_class:
                x1 = int(detection[3] * w)
                y1 = int(detection[4] * h)
                x2 = int(detection[5] * w)
                y2 = int(detection[6] * h)
                
                # Анализ позы (верхняя часть тела)
                # Если руки выше головы — считаем поднятыми
                roi = frame[y1:y1+(y2-y1)//3, x1:x2]
                
                detections.append({
                    "bbox": [x1, y1, x2, y2],
                    "confidence": float(confidence),
                    "hand_raised": self._check_hand_raised(roi)
                })
        
        return detections
    
    def _check_hand_raised(self, roi: np.ndarray) -> bool:
        """Простая эвристика для детекции поднятой руки"""
        if roi.size == 0:
            return False
        # Анализ движения / цвета кожи в верхней части
        # Для MVP: используем простую логику
        return True  # Заглушка — доработать с pose estimation
```

---

## Сценарий демонстрации (5 минут)

### Подготовка
- Pi 5 подключён к монитору/проектору
- Дашборд открыт в браузере
- ESP32 с датчиком CO₂ включён
- 2-3 micro:bit у "учеников"
- C270 направлена на аудиторию

### Демо-скрипт

| Время | Действие | Что показываем |
|-------|----------|----------------|
| 0:00 | Приветствие | "MIRA — умный класс" |
| 0:30 | **CO₂ демо** | Дышим на датчик → график растёт → alert |
| 1:30 | **Голосовой вопрос** | "Что такое фотосинтез?" → ответ вслух |
| 2:30 | **Голосование** | "Кто понял?" → micro:bit → статистика |
| 3:30 | **Детекция рук** | Поднимаем руку → подсветка на экране |
| 4:30 | **Итоги** | Единый дашборд, стоимость, масштабируемость |

---

## Следующие шаги

1. **Сегодня**: Установить Raspberry Pi OS, настроить C270
2. **Завтра**: Базовый MQTT + дашборд
3. **3-5 дней**: OpenAI интеграция (голос)
4. **Неделя**: ESP32 + CO₂ датчик
5. **10 дней**: micro:bit голосование
6. **2 недели**: Детекция рук (OpenVINO)
7. **15 февраля**: Рабочий прототип!
