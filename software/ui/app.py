import os
import queue
from ui.drawing import IMAGES_DIR, Overlay, SwayAnimation
from ui.screens import BOOT_CHAN_POS, BootScreen, BatteryProfileScreen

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

    # boot-chan, still (for screens drawn once) and swaying +-10 degrees on
    # the boot and home screens. The sway frames are rendered once here in
    # the background, not per screen, because HomeScreen is rebuilt on every
    # visit; screens show her still until they're ready (~0.5 s on the Pi)
    self.boot_chan = Overlay(os.path.join(IMAGES_DIR, "boot-chan-no-bg.png"))
    self.boot_chan_sway = SwayAnimation(self.boot_chan, *BOOT_CHAN_POS)
    self.boot_chan_sway.start()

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

      next_screen = self.screen.handle(event)

      if next_screen is not None:
        self.switch_to(next_screen)
        # anything still queued was meant for the old screen; e.g. a bounced
        # shutter press must not take a photo on the camera screen it just opened
        self.drop_queued_events()
        return

  def drop_queued_events(self):
    while True:
      try:
        self.events.get_nowait()
      except queue.Empty:
        return

  def run(self):
    while True:
      self.process_events()
      self.switch_to(self.screen.update())
      self.display.show(self.screen.render(), self.screen.frame_delay_ms)
