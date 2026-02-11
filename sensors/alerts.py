"""MIRA Alerts — Threshold-based alert system for air quality."""

import time
from dataclasses import dataclass, field

from core.config import config
from core.mqtt_handler import mqtt_handler


@dataclass
class Alert:
    level: str          # "warning" | "critical"
    message: str
    co2: int
    timestamp: float = field(default_factory=time.time)


class AlertManager:
    """Monitors CO₂ levels and publishes alerts via MQTT."""

    def __init__(self):
        self.alerts: list[Alert] = []
        self._last_alert_time: float = 0
        self._cooldown: int = 30  # Minimum seconds between alerts

    def check(self, topic: str, data: dict):
        """MQTT callback: check sensor data against thresholds."""
        co2 = int(data.get("co2", 0))
        now = time.time()

        # Cooldown to avoid alert spam
        if now - self._last_alert_time < self._cooldown:
            return

        alert = None

        if co2 >= config.CO2_CRITICAL:
            alert = Alert(
                level="critical",
                message=f"⚠️ CO₂ critically high: {co2} ppm! Open windows immediately!",
                co2=co2,
            )
        elif co2 >= config.CO2_WARNING:
            alert = Alert(
                level="warning",
                message=f"⚡ CO₂ elevated: {co2} ppm. Consider ventilation.",
                co2=co2,
            )

        if alert:
            self.alerts.append(alert)
            self._last_alert_time = now
            # Publish alert to dashboard and ESP32 LED controller
            mqtt_handler.publish(config.TOPIC_ALERTS, {
                "level": alert.level,
                "message": alert.message,
                "co2": alert.co2,
                "timestamp": alert.timestamp,
            })
            print(f"[Alert] {alert.message}")

    def get_recent(self, count: int = 10) -> list[dict]:
        """Get recent alerts for dashboard."""
        return [
            {
                "level": a.level,
                "message": a.message,
                "co2": a.co2,
                "time": round(a.timestamp),
            }
            for a in self.alerts[-count:]
        ]


# Singleton
alert_manager = AlertManager()
