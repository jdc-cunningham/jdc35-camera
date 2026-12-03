#!/usr/bin/env -S python

# this minimal code sample will display Osaka when running successfully

import cv2
import numpy as np
import time
from camera.camera import Camera
from interface.button import Button
from interface.screen import Screen
from menu.menu import Menu
from state.state import State

camera = Camera()
state = State(camera)
button = Button(state)
screen = Screen(state)
menu = Menu("OpenCV GUI", state, screen, camera)
menu.setup_window()

# render menu
while True:
  try:
    cv2.imshow(menu.window_name, menu.get_menu_scene())
    # in camera mode get_preview_frame() already blocks until the next frame,
    # so only poll GUI events briefly; static menus don't need fast redraws
    cv2.waitKey(1 if state.camera_active else 50)
    
    if state.booting:
      time.sleep(5)
      state.booting = False
  except KeyboardInterrupt:
    break

if camera.recording_video:
  camera.stop_video_recording() # let ffmpeg finish the .mp4
camera.wait_for_saves() # finish writing any photos still in progress
cv2.destroyAllWindows()
