import cv2
import os
import queue
from ui.drawing import IMAGES_DIR, Overlay
from ui.screens import BootScreen

# Owns the window, the event queue and the current screen.
#
# Input threads (button, touch) only put events on self.events; everything
# else - screen changes, camera actions - happens here on the main thread.
class App:
  def __init__(self, camera, window_name="OpenCV GUI"):
    self.camera = camera
    self.window_name = window_name
    self.events = queue.Queue()

    # TODO: animate boot-chan (rotate / scale up and down)
    # - use cv2.getRotationMatrix2D(center, angle, scale) + cv2.warpAffine on
    #   the RGBA image, not pure numpy (much slower on the Pi 3B)
    # - pre-render the whole loop once at startup (e.g. 60 frames, blended
    #   onto the background) and just cycle through them in the screen's
    #   render(), so each frame only costs the imshow
    # - size the canvas for the largest angle/scale so corners don't clip
    # - set that screen's frame_delay_ms to ~33 while animating for smoother
    #   motion (static screens use 50)
    self.boot_chan = Overlay(os.path.join(IMAGES_DIR, "boot-chan-no-bg.png"))

    self.screen = BootScreen(self)

  def setup_window(self, touch):
    cv2.namedWindow(self.window_name, cv2.WINDOW_NORMAL)
    cv2.setWindowProperty(self.window_name, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN) # hide GUI window border and menu buttons
    cv2.setMouseCallback(self.window_name, touch.handle_touch)

  def switch_to(self, next_screen):
    if next_screen is not None:
      self.screen = next_screen

  def process_events(self):
    while True:
      try:
        event = self.events.get_nowait()
      except queue.Empty:
        return

      self.switch_to(self.screen.handle(event))

  def run(self):
    while True:
      self.process_events()
      self.switch_to(self.screen.update())
      cv2.imshow(self.window_name, self.screen.render())
      cv2.waitKey(self.screen.frame_delay_ms) # also delivers touch callbacks
