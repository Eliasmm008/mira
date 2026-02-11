"""
MIRA Student micro:bit Firmware
=================================
Flash via: https://python.microbit.org

IMPORTANT: Change STUDENT_ID for each device! (1, 2, 3, 4, 5...)

Button A = Vote A (Yes / Option 1)
Button B = Vote B (No / Option 2)
A+B      = Vote C (Maybe / Option 3) [optional]

Display: shows student ID number
On vote: shows checkmark/X briefly
"""
from microbit import *
import radio

# ==============================
# CHANGE THIS FOR EACH DEVICE!
STUDENT_ID = "1"
# ==============================

# Must match gateway!
radio.config(group=1, power=7)
radio.on()

display.show(STUDENT_ID)

while True:
    if button_a.was_pressed() and button_b.was_pressed():
        # Both buttons = option C
        radio.send(STUDENT_ID + ":C")
        display.show(Image.CONFUSED)
        sleep(500)
        display.show(STUDENT_ID)

    elif button_a.was_pressed():
        radio.send(STUDENT_ID + ":A")
        display.show(Image.YES)
        sleep(500)
        display.show(STUDENT_ID)

    elif button_b.was_pressed():
        radio.send(STUDENT_ID + ":B")
        display.show(Image.NO)
        sleep(500)
        display.show(STUDENT_ID)
