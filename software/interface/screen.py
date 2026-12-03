import cv2

class Touch:
  def __init__(self):
    pass

  def handle_touch(self, event, x, y, flags, param):
    if event == cv2.EVENT_LBUTTONDOWN:
      print(x, y)
