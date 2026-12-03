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

    if self.camera_active is not True:
      self.camera_active = True
    elif self.camera.video_mode:
      self.camera.toggle_video_recording()
    else:
      self.camera.take_picture()
