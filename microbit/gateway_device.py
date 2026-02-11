"""
MIRA Gateway micro:bit Firmware
================================
Flash via: https://python.microbit.org

Receives radio messages from student micro:bits
and forwards them to Raspberry Pi via USB Serial.

Display: "T" (Teacher/Gateway mode)
On receive: shows checkmark briefly

Connect to Pi via USB cable.
On Pi, read with: cat /dev/ttyACM0
"""
from microbit import *
import radio

# Must match student devices!
radio.config(group=1, power=7)
radio.on()

display.show("T")

while True:
    msg = radio.receive()
    if msg:
        # Forward to Pi via USB Serial
        print(msg)
        # Visual confirmation
        display.show(Image.YES)
        sleep(200)
        display.show("T")
