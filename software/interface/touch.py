import cv2

# Only turns touches into events; what a tap does is up to the current
# screen (see ui/screens.py)
class Touch:
  def __init__(self, events):
    self.events = events

  # registered with cv2.setMouseCallback in App.setup_window
  def handle_touch(self, event, x, y, flags, param):
    if event == cv2.EVENT_LBUTTONDOWN:
      self.events.put(("tap", x, y))
      print(x, y)
