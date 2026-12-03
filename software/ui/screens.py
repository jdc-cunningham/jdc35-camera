import cv2
import time
from database import db
from ui.drawing import SCREEN_W, YELLOW, WHITE, blank_screen, text

# Each screen owns its drawing, its input handling and its timers.
#
#   handle(event) - react to an input event; return the next screen or None
#   update()      - called every loop for timers; return the next screen or None
#   render()      - return the image to show; must not change state
#
# Events are tuples: ("shutter",) or ("tap", x, y)

class Screen:
  frame_delay_ms = 50 # static screens don't need fast redraws

  def __init__(self, app):
    self.app = app

  def handle(self, event):
    return None

  def update(self):
    return None

  def render(self):
    raise NotImplementedError


class BootScreen(Screen):
  DURATION_S = 5

  def __init__(self, app, next_screen=None):
    super().__init__(app)
    self.started = time.time()
    self.next_screen = next_screen or HomeScreen # class to show after booting
    self.image = self.draw()

  def update(self):
    if time.time() - self.started >= self.DURATION_S:
      return self.next_screen(self.app)

  def render(self):
    return self.image

  # this could actually read from the output of /etc/os-release, inxi, uname, etc...
  # this is larping for now
  def draw(self):
    img = blank_screen()
    self.app.boot_chan.draw(img, 300, 150)

    text(img, 'camera name:', (20, 30), color=YELLOW)
    text(img, 'JDC35', (190, 30))
    text(img, 'system:', (20, 60), color=YELLOW)
    text(img, 'Raspberry Pi 3B', (118, 60))
    text(img, 'os:', (20, 90), color=YELLOW)
    text(img, 'Raspberry Pi OS Lite 64-bit', (59, 90))
    text(img, 'linux kernel:', (20, 120), color=YELLOW)
    text(img, '6.18.65+rpt-rpi-v8', (168, 120))
    text(img, 'hardware:', (20, 150), color=YELLOW)
    text(img, 'cortex-a53 ARMv8', (144, 150))
    text(img, 'quad-core 1GB RAM', (144, 180))

    return img


class HomeScreen(Screen):
  def __init__(self, app):
    super().__init__(app)
    self.image = self.draw()

  def handle(self, event):
    if event[0] == "shutter":
      return PreviewScreen(self.app)

  def render(self):
    return self.image

  def draw(self):
    img = blank_screen()
    text(img, 'Home Menu', (20, 40), scale=1.5, color=YELLOW)
    self.app.boot_chan.draw(img, 300, 150)
    return img


class PreviewScreen(Screen):
  # get_preview_frame() already waits for the next camera frame, so the loop
  # only needs to poll the GUI briefly
  frame_delay_ms = 1
  IDLE_TIMEOUT_S = 10
  SELF_TIMER_S = 5

  def __init__(self, app):
    super().__init__(app)
    self.camera = app.camera
    self.last_activity = time.time()
    self.self_timer_fires_at = None # set while the shutter delay counts down

  def handle(self, event):
    self.last_activity = time.time()

    if event[0] == "shutter":
      if self.camera.video_mode:
        self.camera.toggle_video_recording()
      elif self.camera.shutter_delay_on:
        # counted down in update() so the preview keeps running meanwhile
        if self.self_timer_fires_at is None:
          self.self_timer_fires_at = time.time() + self.SELF_TIMER_S
      else:
        self.camera.take_picture()

  def update(self):
    if self.self_timer_fires_at is not None and time.time() >= self.self_timer_fires_at:
      self.self_timer_fires_at = None
      self.last_activity = time.time()
      self.camera.take_picture()

    busy = self.camera.recording_video or self.self_timer_fires_at is not None

    if not busy and time.time() - self.last_activity >= self.IDLE_TIMEOUT_S:
      return HomeScreen(self.app)

  def render(self):
    frame = self.camera.get_preview_frame()

    if self.self_timer_fires_at is not None:
      remaining = max(1, int(self.self_timer_fires_at - time.time() + 0.999))
      text(frame, str(remaining), (SCREEN_W // 2 - 20, 80), scale=2.5, color=WHITE, thickness=4)

    if self.camera.recording_video:
      cv2.circle(frame, (SCREEN_W - 30, 30), 10, (0, 0, 255), -1)
      text(frame, 'REC', (SCREEN_W - 100, 40), scale=0.8, color=(0, 0, 255))

    return frame


# Battery life profile: alternates 1 min of live preview with 1 min of
# preview off until the battery dies. Cron counts uptime minutes meanwhile,
# and at the next boot battery/uptime.py stores the uptime reached as
# max_uptime_minutes. Start fully charged with `python main.py --battery-profile`.
# Pressing the shutter cancels the profile.
class BatteryProfileScreen(Screen):
  PHASE_S = 60

  def __init__(self, app):
    super().__init__(app)
    self.camera = app.camera
    self.started = time.time()
    self.uptime_min = db.get_int(db.UPTIME_MINUTES)
    self.uptime_checked = self.started
    db.set_value(db.BATTERY_PROFILING, 1)

  @property
  def preview_on(self):
    return int((time.time() - self.started) // self.PHASE_S) % 2 == 0

  @property
  def frame_delay_ms(self):
    return 1 if self.preview_on else 50

  def handle(self, event):
    if event[0] == "shutter":
      db.set_value(db.BATTERY_PROFILING, 0)
      return HomeScreen(self.app)

  def update(self):
    # cron updates the value once a minute; no need to read it every frame
    if time.time() - self.uptime_checked >= 10:
      self.uptime_min = db.get_int(db.UPTIME_MINUTES)
      self.uptime_checked = time.time()

  def render(self):
    frame = self.camera.get_preview_frame() if self.preview_on else blank_screen()
    phase = "preview on" if self.preview_on else "preview off"
    text(frame, f'battery profile: {phase}', (20, 40), color=YELLOW)
    text(frame, f'uptime: {self.uptime_min} min', (20, 75))
    return frame
