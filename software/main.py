#!/usr/bin/env -S python

# this minimal code sample will display Osaka when running successfully

import cv2
import numpy as np
import time
from interface.screen import Touch
from menu.menu import Menu
from state.state import State

state = State()
touch_interface = Touch()
menu = Menu("OpenCV GUI", state, touch_interface)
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
