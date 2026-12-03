#!/usr/bin/env -S python

import cv2
from camera.camera import Camera
from interface.button import Button
from interface.touch import Touch
from ui.app import App

camera = Camera()
app = App(camera)
button = Button(app.events)
touch = Touch(app.events)
app.setup_window(touch)

try:
  app.run()
except KeyboardInterrupt:
  pass
finally:
  if camera.recording_video:
    camera.stop_video_recording() # let ffmpeg finish the .mp4
  camera.wait_for_saves() # finish writing any photos still in progress
  cv2.destroyAllWindows()
