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
    while True:
      if GPIO.input(4) == GPIO.HIGH:
        self.state.shutter_button_pressed()
        print("SHUTTER")

      time.sleep(0.1)
