"""
MIRA ESP32-S3 Sensor Node — MicroPython
=========================================
Flash via Thonny or mpremote.

Reads SCD41 CO₂/Temperature/Humidity sensor via I2C
and publishes data to MQTT broker on Raspberry Pi.

Wiring (ESP32-S3):
    SCD41 SDA → GPIO 8
    SCD41 SCL → GPIO 9
    SCD41 VCC → 3.3V
    SCD41 GND → GND

Dependencies: umqtt.simple (install via upip or copy manually)
"""
import time
import json
from machine import I2C, Pin

try:
    from umqtt.simple import MQTTClient
except ImportError:
    print("ERROR: umqtt.simple not found. Install with: upip.install('micropython-umqtt.simple')")
    raise

import network

# ==============================
# CONFIGURATION — CHANGE THESE!
WIFI_SSID = "YOUR_WIFI_SSID"
WIFI_PASS = "YOUR_WIFI_PASSWORD"
MQTT_BROKER = "RASPBERRY_PI_IP"  # e.g., "192.168.1.100"
# ==============================

MQTT_TOPIC = b"mira/sensors/co2"
SCD41_ADDR = 0x62
READ_INTERVAL = 5  # seconds


def connect_wifi():
    """Connect to Wi-Fi network."""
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
    return wlan


def init_scd41(i2c):
    """Initialize SCD41 sensor — stop any previous measurement, then start periodic."""
    # Stop previous measurement
    i2c.writeto(SCD41_ADDR, bytes([0x3F, 0x86]))
    time.sleep(0.5)
    # Start periodic measurement
    i2c.writeto(SCD41_ADDR, bytes([0x21, 0xB1]))
    time.sleep(0.5)
    print("SCD41 initialized")


def read_scd41(i2c):
    """Read CO₂, temperature, humidity from SCD41."""
    # Check data ready
    i2c.writeto(SCD41_ADDR, bytes([0xE4, 0xB8]))
    time.sleep(0.05)
    ready = i2c.readfrom(SCD41_ADDR, 3)
    if (ready[0] << 8 | ready[1]) & 0x07FF == 0:
        return None  # Data not ready

    # Read measurement
    i2c.writeto(SCD41_ADDR, bytes([0xEC, 0x05]))
    time.sleep(0.01)
    data = i2c.readfrom(SCD41_ADDR, 9)

    co2 = data[0] << 8 | data[1]
    temp_raw = data[3] << 8 | data[4]
    hum_raw = data[6] << 8 | data[7]

    temperature = -45 + 175 * (temp_raw / 65535)
    humidity = 100 * (hum_raw / 65535)

    return {
        "co2": co2,
        "temp": round(temperature, 1),
        "hum": round(humidity, 1),
    }


def main():
    # Connect Wi-Fi
    connect_wifi()

    # Init I2C
    i2c = I2C(0, scl=Pin(9), sda=Pin(8), freq=100000)

    # Scan for devices
    devices = i2c.scan()
    print(f"I2C devices: {[hex(d) for d in devices]}")
    if SCD41_ADDR not in devices:
        print(f"WARNING: SCD41 (0x{SCD41_ADDR:02x}) not found!")
        print("Check wiring: SDA→GPIO8, SCL→GPIO9, VCC→3.3V")
        return

    init_scd41(i2c)

    # Connect MQTT
    client = MQTTClient("esp32-sensor", MQTT_BROKER)
    client.connect()
    print(f"MQTT connected to {MQTT_BROKER}")

    # Main loop
    print("Starting sensor readings...")
    while True:
        reading = read_scd41(i2c)
        if reading:
            payload = json.dumps(reading)
            client.publish(MQTT_TOPIC, payload)
            print(f"CO₂: {reading['co2']}ppm  T: {reading['temp']}°C  H: {reading['hum']}%")
        time.sleep(READ_INTERVAL)


if __name__ == "__main__":
    main()
