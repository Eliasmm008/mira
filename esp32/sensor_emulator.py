"""
MIRA CO₂ Sensor Emulator — MicroPython (ESP32-S3)
===================================================
Plan B: Use when physical SCD41 sensor is unavailable.

Generates realistic CO₂ data. Listens for MQTT commands to simulate
"breathing on sensor" effect during demo.

Send MQTT command to trigger CO₂ rise:
    mosquitto_pub -t "mira/demo/trigger" -m "breathe"
"""
import time
import json
import random
from machine import Pin

try:
    from umqtt.simple import MQTTClient
except ImportError:
    print("ERROR: umqtt.simple not found")
    raise

import network

# ==============================
# CONFIGURATION — CHANGE THESE!
WIFI_SSID = "YOUR_WIFI_SSID"
WIFI_PASS = "YOUR_WIFI_PASSWORD"
MQTT_BROKER = "RASPBERRY_PI_IP"
# ==============================

MQTT_TOPIC_DATA = b"mira/sensors/co2"
MQTT_TOPIC_TRIGGER = b"mira/demo/trigger"

# Simulation state
co2 = 450
rising = False
temperature = 23.5
humidity = 45.0


def connect_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if not wlan.isconnected():
        print(f"Connecting to {WIFI_SSID}...")
        wlan.connect(WIFI_SSID, WIFI_PASS)
        for _ in range(20):
            if wlan.isconnected():
                break
            time.sleep(1)
    if wlan.isconnected():
        print(f"Connected! IP: {wlan.ifconfig()[0]}")
    else:
        raise RuntimeError("Wi-Fi connection failed")


def on_message(topic, msg):
    """Handle MQTT commands."""
    global rising
    msg_str = msg.decode()
    print(f"Command: {msg_str}")
    if msg_str == "breathe":
        rising = True
        print(">>> Simulating CO₂ rise!")


def main():
    global co2, rising, temperature, humidity

    connect_wifi()

    client = MQTTClient("esp32-emulator", MQTT_BROKER)
    client.set_callback(on_message)
    client.connect()
    client.subscribe(MQTT_TOPIC_TRIGGER)
    print(f"MQTT connected. Listening for commands on {MQTT_TOPIC_TRIGGER}")

    led = Pin(2, Pin.OUT)  # Built-in LED for status

    while True:
        # Check for incoming commands
        client.check_msg()

        # Simulate CO₂ dynamics
        if rising:
            co2 += random.randint(60, 100)  # Fast rise (breathing effect)
            if co2 > 2200:
                rising = False
                print(">>> Peak reached, CO₂ declining")
        else:
            if co2 > 450:
                co2 -= random.randint(3, 8)  # Slow natural decline
            else:
                co2 = 400 + random.randint(0, 80)  # Normal fluctuation

        # Small natural variations
        temperature = 23.0 + random.uniform(-0.5, 0.5)
        humidity = 45.0 + random.uniform(-2, 2)

        # Publish
        data = json.dumps({
            "co2": co2,
            "temp": round(temperature, 1),
            "hum": round(humidity, 1),
        })
        client.publish(MQTT_TOPIC_DATA, data)

        # LED blink = alive
        led.value(1)
        time.sleep(0.1)
        led.value(0)

        print(f"[EMU] CO₂: {co2}ppm  T: {temperature:.1f}°C  H: {humidity:.1f}%")
        time.sleep(2)


if __name__ == "__main__":
    main()
