#!/usr/bin/env -S python

# this minimal code sample will display Osaka when running successfully

import cv2
import numpy as np
from menu.menu import gen_splash_screen

# setup GUI window
window_name = "OpenCV GUI"
window_width = 640
window_height = 480
boot_scene = gen_splash_screen()

# mouse callback
def on_mouse(event, x, y, flags, param):
  if event == cv2.EVENT_LBUTTONDOWN:
    print("lb")

# setup the window
cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
cv2.setWindowProperty(window_name, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN) # hide GUI window border and menu buttons
cv2.setMouseCallback(window_name, on_mouse)
cv2.imshow(window_name, boot_scene)

# render menu
while True:
  try:
    cv2.imshow(window_name, boot_scene)
    cv2.waitKey(17)
  except KeyboardInterrupt:
    break

cv2.destroyAllWindows()
