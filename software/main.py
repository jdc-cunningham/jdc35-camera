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
    cv2.waitKey(17)
    
    if state.booting:
      time.sleep(3)
      state.booting = False
  except KeyboardInterrupt:
    break

cv2.destroyAllWindows()
