import time

class State:
  def __init__(self):
    self.booting = True
    self.screen_tapped_time = 0
    self.shutter_pressed_time = 0 # epoch for elapsed time

  def shutter_button_pressed(self):
    self.shutter_pressed_time = int(time.time())
