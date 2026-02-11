"""MIRA Air Quality — Processes CO₂, temperature, humidity from ESP32-S3 sensors."""

import time
from collections import deque
from dataclasses import dataclass, field

from core.config import config


@dataclass
class SensorReading:
    co2: int = 0           # ppm
    temperature: float = 0  # °C
    humidity: float = 0     # %
    timestamp: float = field(default_factory=time.time)


class AirQualityMonitor:
    """Tracks air quality readings and maintains history for dashboard graphs."""

    MAX_HISTORY = 300  # 5 minutes at 1 reading/sec

    def __init__(self):
        self.current = SensorReading()
        self.history: deque[SensorReading] = deque(maxlen=self.MAX_HISTORY)

    def update(self, topic: str, data: dict):
        """MQTT callback: update current reading from ESP32 sensor data.
        
        Expected data format: {"co2": 450, "temp": 23.5, "hum": 45}
        """
        self.current = SensorReading(
            co2=int(data.get("co2", 0)),
            temperature=float(data.get("temp", 0)),
            humidity=float(data.get("hum", 0)),
        )
        self.history.append(self.current)

    def get_status(self) -> str:
        """Get human-readable air quality status."""
        co2 = self.current.co2
        if co2 < config.CO2_WARNING:
            return "good"
        elif co2 < config.CO2_CRITICAL:
            return "warning"
        return "critical"

    def get_history_json(self) -> list[dict]:
        """Get history as list of dicts for dashboard chart."""
        return [
            {
                "co2": r.co2,
                "temp": round(r.temperature, 1),
                "hum": round(r.humidity, 1),
                "time": round(r.timestamp),
            }
            for r in self.history
        ]

    def get_current_json(self) -> dict:
        """Get current reading for dashboard."""
        return {
            "co2": self.current.co2,
            "temp": round(self.current.temperature, 1),
            "hum": round(self.current.humidity, 1),
            "status": self.get_status(),
        }


# Singleton
air_monitor = AirQualityMonitor()
