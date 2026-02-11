"""
MIRA ESP32-S3 LED Controller — MicroPython
=============================================
Optional: RGB LED visual alerts based on MQTT messages.

Subscribes to mira/alerts and changes LED color:
    Green  = air quality good
    Yellow = CO₂ warning (>1000 ppm)
    Red    = CO₂ critical (>1500 ppm)

Wiring:
    RGB LED R → GPIO 5 (via 220Ω resistor)
    RGB LED G → GPIO 6 (via 220Ω resistor)
    RGB LED B → GPIO 7 (via 220Ω resistor)
    Common cathode → GND
"""
import time
import json
from machine import Pin, PWM

try:
    from umqtt.simple import MQTTClient
except ImportError:
    raise ImportError("umqtt.simple required")

import network

# ==============================
WIFI_SSID = "YOUR_WIFI_SSID"
WIFI_PASS = "YOUR_WIFI_PASSWORD"
MQTT_BROKER = "RASPBERRY_PI_IP"
# ==============================

# RGB LED pins
led_r = PWM(Pin(5), freq=1000, duty=0)
led_g = PWM(Pin(6), freq=1000, duty=0)
led_b = PWM(Pin(7), freq=1000, duty=0)


def set_color(r, g, b):
    """Set RGB LED color (0-255 each)."""
    led_r.duty(r * 4)  # PWM duty 0-1023
    led_g.duty(g * 4)
    led_b.duty(b * 4)


def connect_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if not wlan.isconnected():
        wlan.connect(WIFI_SSID, WIFI_PASS)
        for _ in range(20):
            if wlan.isconnected():
                break
            time.sleep(1)
    if wlan.isconnected():
        print(f"Connected! IP: {wlan.ifconfig()[0]}")
    else:
        raise RuntimeError("Wi-Fi failed")


def on_message(topic, msg):
    data = json.loads(msg)
    level = data.get("level", "")

    if level == "critical":
        # Red blinking
        for _ in range(5):
            set_color(255, 0, 0)
            time.sleep(0.3)
            set_color(0, 0, 0)
            time.sleep(0.3)
        set_color(255, 0, 0)
    elif level == "warning":
        set_color(255, 165, 0)  # Orange/yellow
    else:
        set_color(0, 255, 0)  # Green


def main():
    connect_wifi()

    client = MQTTClient("esp32-led", MQTT_BROKER)
    client.set_callback(on_message)
    client.connect()
    client.subscribe(b"mira/alerts")
    print("LED controller ready")

    # Start green
    set_color(0, 255, 0)

    while True:
        client.check_msg()
        time.sleep(0.1)


if __name__ == "__main__":
    main()
