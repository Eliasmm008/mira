"""MIRA MQTT Handler — routes messages between sensors, micro:bits, and dashboard."""

import json
from typing import Callable

import paho.mqtt.client as mqtt

from .config import config


class MQTTHandler:
    """Central MQTT message router for MIRA."""

    def __init__(self):
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message
        self._handlers: dict[str, list[Callable]] = {}

    def connect(self):
        """Connect to MQTT broker."""
        self.client.connect(config.MQTT_BROKER, config.MQTT_PORT)
        self.client.loop_start()
        print(f"[MQTT] Connected to {config.MQTT_BROKER}:{config.MQTT_PORT}")

    def disconnect(self):
        """Disconnect from MQTT broker."""
        self.client.loop_stop()
        self.client.disconnect()
        print("[MQTT] Disconnected")

    def subscribe(self, topic: str, handler: Callable):
        """Subscribe to topic with a handler function."""
        if topic not in self._handlers:
            self._handlers[topic] = []
            self.client.subscribe(topic)
        self._handlers[topic].append(handler)
        print(f"[MQTT] Subscribed to {topic}")

    def publish(self, topic: str, data: dict | str):
        """Publish message to topic."""
        if isinstance(data, dict):
            payload = json.dumps(data)
        else:
            payload = str(data)
        self.client.publish(topic, payload)

    def _on_connect(self, client, userdata, flags, rc, properties=None):
        """Callback when connected to broker."""
        if rc == 0:
            print("[MQTT] Connection successful")
            # Re-subscribe to all topics on reconnect
            for topic in self._handlers:
                client.subscribe(topic)
        else:
            print(f"[MQTT] Connection failed with code {rc}")

    def _on_message(self, client, userdata, msg):
        """Route incoming messages to registered handlers."""
        topic = msg.topic
        try:
            payload = json.loads(msg.payload.decode())
        except (json.JSONDecodeError, UnicodeDecodeError):
            payload = msg.payload.decode()

        if topic in self._handlers:
            for handler in self._handlers[topic]:
                try:
                    handler(topic, payload)
                except Exception as e:
                    print(f"[MQTT] Error in handler for {topic}: {e}")


# Singleton instance
mqtt_handler = MQTTHandler()
