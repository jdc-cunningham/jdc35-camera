import RPi.GPIO as GPIO
import time
from threading import Thread

class Button:
  def __init__(self, state):
    self.state = state

    GPIO.setmode(GPIO.BCM)
    GPIO.setup(4, GPIO.IN, pull_up_down=GPIO.PUD_DOWN) # shutter
    self.start()

  def start(self):
    Thread(target=self.listen).start()

  def listen(self):
    was_pressed = False

    while True:
      pressed = GPIO.input(4) == GPIO.HIGH

      # act once per press (up -> down), not repeatedly while held
      if pressed and not was_pressed:
        self.state.shutter_button_pressed()
        print("SHUTTER")

      was_pressed = pressed
      time.sleep(0.05)
