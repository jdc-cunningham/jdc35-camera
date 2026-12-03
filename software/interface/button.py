import RPi.GPIO as GPIO
import time
from threading import Thread

SHUTTER_PIN = 4 # BCM

# Only turns GPIO presses into events; what a press does is up to the
# current screen (see ui/screens.py)
class Button:
  def __init__(self, events):
    self.events = events

    GPIO.setmode(GPIO.BCM)
    GPIO.setup(SHUTTER_PIN, GPIO.IN, pull_up_down=GPIO.PUD_DOWN)
    self.start()

  def start(self):
    # daemon so Ctrl+C can exit the program
    Thread(target=self.listen, daemon=True).start()

  # a mechanical button "bounces" (flickers on/off for a few ms) on press and
  # release; ignore any new press this soon after the last one
  DEBOUNCE_S = 0.3

  def listen(self):
    was_pressed = False
    last_press = 0

    while True:
      pressed = GPIO.input(SHUTTER_PIN) == GPIO.HIGH

      # act once per press (up -> down), not repeatedly while held
      if pressed and not was_pressed and time.time() - last_press >= self.DEBOUNCE_S:
        last_press = time.time()
        self.events.put(("shutter",))
        print("SHUTTER")

      was_pressed = pressed
      time.sleep(0.05)
