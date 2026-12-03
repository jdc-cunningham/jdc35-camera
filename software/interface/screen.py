import cv2
import time

class Screen:
  def __init__(self, state):
    self.state = state

  def handle_touch(self, event, x, y, flags, param):
    if event == cv2.EVENT_LBUTTONDOWN:
      self.state.screen_tapped_time = int(time.time())
      print(x, y)
