import os
import queue
from ui.drawing import IMAGES_DIR, Overlay
from ui.screens import BootScreen, BatteryProfileScreen

# Owns the event queue, the current screen and the main loop. Where frames
# go is up to the display (ui/display.py): the Pi's screen, a dev window on
# a PC, or PNG files.
#
# Input (button, touch, dev keyboard) only puts events on self.events;
# everything else - screen changes, camera actions - happens here on the
# main thread.
class App:
  def __init__(self, camera, events, battery_profile=False):
    self.camera = camera
    self.events = events
    self.display = None # set by attach_display()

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

    self.screen = BootScreen(self, BatteryProfileScreen if battery_profile else None)

  def attach_display(self, display):
    self.display = display
    self.display.screen_changed(self.screen)

  def switch_to(self, next_screen):
    if next_screen is not None:
      self.screen = next_screen
      self.display.screen_changed(next_screen)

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
      self.display.show(self.screen.render(), self.screen.frame_delay_ms)
