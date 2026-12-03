# User-facing camera settings: the value tables, stepping through them and
# how they're displayed. No picamera2 here, so Camera and FakeCamera share it
# and the dev window behaves like the Pi.
#
# Subclasses implement apply_settings() to push the values to the hardware.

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

# preview-only digital zoom, a focus aid; photos always use the full frame
ZOOM_LEVELS = [1, 3, 5]

# shutter delay choices in seconds, 0 = off
SHUTTER_DELAYS = [0, 2, 5, 10]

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
    self.shutter_delay_s = 0 # seconds between shutter press and capture, 0 = off; counted down by PreviewScreen
    self.video_mode = False # shutter button starts/stops recording instead of taking photos
    self.recording_started_at = None # time.time() when the current recording started
    self.zoom_level = 1
    self.zoom_center = [0.5, 0.5] # centre of the zoomed view, 0-1 across the full frame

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

  # Zoom keeps the current centre, so zooming 3x -> 5x goes deeper into
  # what's on screen rather than jumping back to the middle. All of it is
  # ignored while recording (zoom is preview-only).
  def zoom_in(self):
    if self.recording_video:
      return
    self.zoom_level = step_in(ZOOM_LEVELS, self.zoom_level, 1)
    self.clamp_zoom_center()
    self.apply_settings()

  def zoom_out(self):
    if self.recording_video:
      return
    self.zoom_level = step_in(ZOOM_LEVELS, self.zoom_level, -1)
    if self.zoom_level == 1:
      self.zoom_center = [0.5, 0.5]
    self.clamp_zoom_center()
    self.apply_settings()

  def reset_zoom(self):
    self.zoom_level = 1
    self.zoom_center = [0.5, 0.5]
    self.apply_settings()

  # dx / dy are -1, 0 or 1; moves half the visible width / height, stopping
  # at the edge of the frame
  def pan(self, dx, dy):
    if self.recording_video or self.zoom_level == 1:
      return
    step = 0.5 / self.zoom_level
    self.zoom_center[0] += dx * step
    self.zoom_center[1] += dy * step
    self.clamp_zoom_center()
    self.apply_settings()

  # keep the zoomed view inside the frame
  def clamp_zoom_center(self):
    half = 0.5 / self.zoom_level
    self.zoom_center = [min(max(c, half), 1 - half) for c in self.zoom_center]

  # the zoomed view as (x, y, width, height) inside full_frame, which is
  # (x, y, width, height) too - sensor pixels on the Pi, 640x480 in FakeCamera
  def zoom_crop(self, full_frame):
    fx, fy, fw, fh = full_frame
    w, h = fw / self.zoom_level, fh / self.zoom_level
    x = fx + self.zoom_center[0] * fw - w / 2
    y = fy + self.zoom_center[1] * fh - h / 2
    return (int(round(x)), int(round(y)), int(round(w)), int(round(h)))

  def zoom_display(self):
    return f"{self.zoom_level}x"

  # OSD text
  def shutter_speed_display(self):
    return "SS " + (AUTO if self.auto_exposure else SHUTTER_SPEEDS[self.exposure_time])

  def iso_display(self):
    return "ISO " + (AUTO if self.auto_exposure else str(ISO_GAINS[self.analogue_gain]))

  def white_balance_display(self):
    return "AWB" if self.wb_mode == "Auto" else "WB " + self.wb_mode
