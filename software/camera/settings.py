# User-facing camera settings: the value tables, stepping through them and
# how they're displayed. No picamera2 here, so Camera and FakeCamera share it
# and the dev window behaves like the Pi.
#
# Subclasses implement apply_settings() to push the values to the hardware.

from camera.zoom import Zoom

# exposure time (microseconds) -> display
SHUTTER_SPEEDS = {
  125: "1/8000",
  250: "1/4000",
  500: "1/2000",
  1000: "1/1000",
  2000: "1/500",
  4000: "1/250",
  8000: "1/125",
  16666: "1/60",
  33333: "1/30",
  66666: "1/15",
  125000: "1/8",
  250000: "1/4",
  500000: "1/2",
  1000000: "1",
  2000000: "2",
  4000000: "4",
  8000000: "8",
  15000000: "15",
  30000000: "30"
}

# analogue gain -> "ISO" (gain 1 = ISO 100, doubling per stop; not a real ISO)
ISO_GAINS = {
  1: 100,
  2: 200,
  4: 400,
  8: 800,
  16: 1600,
  22: 2200 # about the IMX477's max analogue gain (~22.26)
}

# ordered warm light -> cool light so stepping is predictable
WB_MODES = ["Auto", "Tung", "Indo", "Fluo", "Dayl", "Clou"]

# shutter delay choices in seconds, 0 = off
SHUTTER_DELAYS = [0, 2, 5, 10]

# B&W contrast (libcamera's Contrast control, 1.0 = the normal tone curve).
# Finer steps around 1 where small changes are easiest to judge
CONTRASTS = [0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.8, 2.0, 2.5, 3.0]

# exposure compensation for auto exposure, in 1/3 stop steps: -2 .. +2 EV.
# Set by dragging the histogram on the camera screen
EV_STEPS_PER_STOP = 3
EV_MAX_STEPS = 6

AUTO = "auto"

def step_in(options, current, delta):
  i = options.index(current) + delta
  return options[max(0, min(len(options) - 1, i))]

class CameraSettings:
  def init_settings(self):
    self.auto_exposure = True # camera picks shutter/gain; "auto" in SS and ISO
    self.exposure_time = 16666 # used when manual
    self.analogue_gain = 1 # used when manual
    self.wb_mode = "Auto"
    self.raw_enabled = False # also save a .dng (sensor data) next to the .jpg
    self.bw_enabled = False # black and white preview, photos and video
    self.contrast = 1.0 # B&W only; colour always uses 1.0
    self.ev_steps = 0 # exposure compensation in 1/3 stops, auto exposure only
    self.shutter_delay_s = 0 # seconds between shutter press and capture, 0 = off; counted down by PreviewScreen
    self.video_mode = False # shutter button starts/stops recording instead of taking photos
    self.recording_started_at = None # time.time() when the current recording started
    self.zoom = Zoom() # preview-only digital zoom, a focus aid; photos always use the full frame

  def apply_settings(self):
    pass

  # Auto exposure covers shutter speed and ISO together. The first step while
  # in auto just switches both to manual at their last manual values (1/60,
  # ISO 100 at start) instead of jumping to an end of the list; later steps
  # move through the list. set_auto_exposure(True) goes back to auto.
  def step_shutter_speed(self, delta):
    if not self.auto_exposure:
      self.exposure_time = step_in(list(SHUTTER_SPEEDS), self.exposure_time, delta)
    self.auto_exposure = False
    self.apply_settings()

  def step_iso(self, delta):
    if not self.auto_exposure:
      self.analogue_gain = step_in(list(ISO_GAINS), self.analogue_gain, delta)
    self.auto_exposure = False
    self.apply_settings()

  def step_white_balance(self, delta):
    self.wb_mode = step_in(WB_MODES, self.wb_mode, delta)
    self.apply_settings()

  def step_contrast(self, delta):
    self.contrast = step_in(CONTRASTS, self.contrast, delta)
    self.apply_settings()

  def set_ev_steps(self, steps):
    steps = max(-EV_MAX_STEPS, min(EV_MAX_STEPS, steps))
    if steps != self.ev_steps:
      self.ev_steps = steps
      self.apply_settings()

  @property
  def exposure_value(self):
    return self.ev_steps / EV_STEPS_PER_STOP

  def toggle_raw(self):
    self.raw_enabled = not self.raw_enabled

  def toggle_bw(self):
    self.bw_enabled = not self.bw_enabled
    self.apply_settings()

  # off -> 2s -> 5s -> 10s -> off. 2s is enough for pressing the button's
  # shake to settle on a tripod (telephoto); 10s to get in the shot
  def cycle_shutter_delay(self):
    i = SHUTTER_DELAYS.index(self.shutter_delay_s)
    self.shutter_delay_s = SHUTTER_DELAYS[(i + 1) % len(SHUTTER_DELAYS)]

  def shutter_delay_display(self):
    return f"{self.shutter_delay_s}s" if self.shutter_delay_s else "off"

  def toggle_video_mode(self):
    if not self.recording_video: # can't switch mid-recording
      self.video_mode = not self.video_mode

  def set_auto_exposure(self, on):
    self.auto_exposure = on
    self.apply_settings()

  # Preview zoom/pan (camera/zoom.py does the maths, shared with the photo
  # viewer). Ignored while recording: zoom is preview-only.
  @property
  def zoom_level(self):
    return self.zoom.level

  def zoom_in(self):
    if self.recording_video:
      return
    self.zoom.zoom_in()
    self.apply_settings()

  def zoom_out(self):
    if self.recording_video:
      return
    self.zoom.zoom_out()
    self.apply_settings()

  def reset_zoom(self):
    self.zoom.reset()
    self.apply_settings()

  # dx / dy are -1, 0 or 1
  def pan(self, dx, dy):
    if self.recording_video:
      return
    self.zoom.pan(dx, dy)
    self.apply_settings()

  # the zoomed view as (x, y, width, height) inside full_frame, which is
  # (x, y, width, height) too - sensor pixels on the Pi, 640x480 in FakeCamera
  def zoom_crop(self, full_frame):
    return self.zoom.crop(full_frame)

  def zoom_display(self):
    return self.zoom.display()

  # OSD text
  def shutter_speed_display(self):
    return "SS " + (AUTO if self.auto_exposure else SHUTTER_SPEEDS[self.exposure_time])

  def iso_display(self):
    return "ISO " + (AUTO if self.auto_exposure else str(ISO_GAINS[self.analogue_gain]))

  def contrast_display(self):
    return f"CON {self.contrast:.1f}"

  # "EV 0", "EV +0.3", "EV -1", "EV -1.7"
  def ev_display(self):
    if self.ev_steps == 0:
      return "EV 0"
    return "EV " + f"{self.exposure_value:+.1f}".replace(".0", "")

  def white_balance_display(self):
    return "AWB" if self.wb_mode == "Auto" else "WB " + self.wb_mode
