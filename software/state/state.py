import time

class State:
  def __init__(self, camera):
    self.booting = True
    self.screen_tapped_time = 0
    self.shutter_pressed_time = 0 # epoch for elapsed time
    self.camera_active = False
    self.camera = camera

  def shutter_button_pressed(self):
    self.shutter_pressed_time = int(time.time())
    self.camera_active = True
