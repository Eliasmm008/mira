"""MIRA Configuration — loads settings from .env file."""

import os
from dataclasses import dataclass, field
from dotenv import load_dotenv

load_dotenv()


@dataclass
class Config:
    # OpenAI
    OPENAI_API_KEY: str = field(default_factory=lambda: os.getenv("OPENAI_API_KEY", ""))
    OPENAI_MODEL: str = "gpt-5-nano"
    WHISPER_MODEL: str = "whisper-1"
    TTS_MODEL: str = "tts-1"
    TTS_VOICE: str = "nova"

    # MQTT
    MQTT_BROKER: str = field(default_factory=lambda: os.getenv("MQTT_BROKER", "localhost"))
    MQTT_PORT: int = 1883

    # MQTT Topics
    TOPIC_CO2: str = "mira/sensors/co2"
    TOPIC_VOTES: str = "mira/classroom/votes"
    TOPIC_HANDS: str = "mira/classroom/hands"
    TOPIC_ALERTS: str = "mira/alerts"
    TOPIC_DEMO_TRIGGER: str = "mira/demo/trigger"

    # Thresholds
    CO2_WARNING: int = 1000    # ppm
    CO2_CRITICAL: int = 1500   # ppm

    # Camera (Logitech C270)
    CAMERA_ID: int = field(default_factory=lambda: int(os.getenv("CAMERA_ID", "0")))
    CAMERA_WIDTH: int = 1280
    CAMERA_HEIGHT: int = 720
    CAMERA_FPS: int = 15  # Lower FPS to save RAM on 2GB Pi

    # Audio
    AUDIO_DEVICE: str = field(default_factory=lambda: os.getenv("AUDIO_DEVICE", "plughw:1,0"))
    AUDIO_RECORD_SECONDS: int = 7
    AUDIO_SAMPLE_RATE: int = 16000

    # Web
    WEB_HOST: str = field(default_factory=lambda: os.getenv("WEB_HOST", "0.0.0.0"))
    WEB_PORT: int = field(default_factory=lambda: int(os.getenv("WEB_PORT", "8000")))

    # micro:bit Gateway
    MICROBIT_SERIAL_PORT: str = "/dev/ttyACM0"
    MICROBIT_BAUD_RATE: int = 115200


config = Config()
