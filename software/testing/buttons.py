# https://raspberrypihq.com/use-a-push-button-with-raspberry-pi-gpio/

import RPi.GPIO as GPIO
import time
from threading import Thread

GPIO.setmode(GPIO.BCM)
GPIO.setup(4,  GPIO.IN, pull_up_down=GPIO.PUD_DOWN) # SHUTTER

# listen for input
while True:
  # upside down
  if GPIO.input(4) == GPIO.HIGH:
    print("SHUTTER")

  time.sleep(0.1)
