import cv2
import time
from battery import uptime
from camera.zoom import Zoom
from database import db
from gallery import thumbnails
from ui.drawing import SCREEN_W, SCREEN_H, YELLOW, WHITE, blank_screen, histogram, iris, text
from ui.widgets import TextButton, hit_test, outlined_text

# Each screen owns its drawing, its input handling and its timers.
#
#   handle(event) - react to an input event; return the next screen or None
#   update()      - called every loop for timers; return the next screen or None
#   render()      - return the image to show; must not change state
#
# Events are tuples: ("shutter",) or ("tap", x, y)
#
# Kept in one file so screens can link to each other without import cycles.

MARGIN = 14
TOP_Y = 34 # text baseline of the top row
BOTTOM_Y = SCREEN_H - 14 # text baseline of the bottom row
RED = (0, 0, 255)
BOOT_CHAN_POS = (300, 150) # top-left of the 314x314 character image

# B&W mode: live histogram top right, under the battery / "back"
# (drawn by ui.drawing.histogram)
HIST_W = 192
HIST_H = 80
HIST_X = SCREEN_W - MARGIN - HIST_W
HIST_Y = 50

# Zoom / pan by tapping an image (camera view and photo viewer):
#   centre 60% (20%-80% across and down) -> zoom in, 1x -> 3x -> 5x
#   outer 20% bands                       -> pan that way when zoomed;
#                                            corners pan diagonally
#
#   +-----+-----------------+-----+
#   | ↖   |       ↑         |   ↗ |   20%
#   +-----+-----------------+-----+
#   |  ←  |      zoom       |  →  |   60%
#   +-----+-----------------+-----+
#   | ↙   |       ↓         |   ↘ |   20%
#   +-----+-----------------+-----+
#
# returns (dx, dy) pan direction, or (0, 0) for the zoom area
EDGE = 0.2

def tap_zone(x, y):
  dx = -1 if x < SCREEN_W * EDGE else (1 if x > SCREEN_W * (1 - EDGE) else 0)
  dy = -1 if y < SCREEN_H * EDGE else (1 if y > SCREEN_H * (1 - EDGE) else 0)
  return dx, dy

# Battery readout, top right of the home, menu and camera screens.
# Read from the database at most every BATTERY_REFRESH_S (cron only changes
# uptime once a minute), shared so switching screens doesn't re-read it.
BATTERY_REFRESH_S = 10
_battery = {"text": "", "checked": 0.0}

def battery_text():
  now = time.time()
  if now - _battery["checked"] >= BATTERY_REFRESH_S:
    _battery["text"] = uptime.remaining_display()
    _battery["checked"] = now
  return _battery["text"]

def draw_battery(img):
  TextButton(None, battery_text(), (SCREEN_W - MARGIN, TOP_Y), align="right").draw(img)

class Screen:
  frame_delay_ms = 50 # static screens don't need fast redraws
  # the App runs the camera only while the current screen has this set
  # (it draws ~300 mA, and a stream left idle on the menus could stall)
  uses_camera = False

  def __init__(self, app):
    self.app = app

  def handle(self, event):
    return None

  def update(self):
    return None

  def render(self):
    raise NotImplementedError

  # for screens with boot-chan: `background` is the screen drawn without her.
  # Returns (still image, background); render with with_boot_chan()
  def prepare_boot_chan(self, background):
    still = self.app.boot_chan.draw(background.copy(), *BOOT_CHAN_POS)
    return still, background

  # swaying once the animation frames are ready, the still image until then
  def with_boot_chan(self, still, background):
    sway = self.app.boot_chan_sway
    if not sway.ready:
      return still
    return sway.draw(background.copy())


class BootScreen(Screen):
  DURATION_S = 5

  def __init__(self, app, next_screen=None):
    super().__init__(app)
    self.started = time.time()
    self.next_screen = next_screen or HomeScreen # class to show after booting
    self.still, self.background = self.prepare_boot_chan(self.draw())

  def update(self):
    if time.time() - self.started >= self.DURATION_S:
      # most of the battery used since the last charge: ask if it's been
      # charged since (yes resets the estimate), and remind to charge if not
      if self.next_screen is HomeScreen and uptime.should_ask_charged():
        return ChargePromptScreen(self.app, then=HomeScreen)
      return self.next_screen(self.app)

  def render(self):
    return self.with_boot_chan(self.still, self.background)

  # this could actually read from the output of /etc/os-release, inxi, uname, etc...
  # this is larping for now
  def draw(self):
    img = blank_screen()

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


# Pages are opened with a back_to: a function that builds the screen "back"
# returns to, so the same page works whether it was opened from home or from
# the camera. e.g. SettingsScreen(app, back_to=HomeScreen)

class HomeScreen(Screen):
  ITEMS = [("camera", "camera"), ("gallery", "gallery"), ("settings", "settings"), ("menu", "menu")]

  def __init__(self, app):
    super().__init__(app)
    self.still, self.background = self.prepare_boot_chan(self.draw())

  def buttons(self):
    return [
      TextButton(key, label, (40, 120 + i * 62), scale=1.0)
      for i, (key, label) in enumerate(self.ITEMS)
    ]

  def handle(self, event):
    if event[0] == "shutter":
      return PreviewScreen(self.app)

    if event[0] != "tap":
      return None

    key = hit_test(self.buttons(), event[1], event[2])

    if key == "camera":
      return PreviewScreen(self.app)
    if key == "gallery":
      return GalleryScreen(self.app, back_to=HomeScreen)
    if key == "settings":
      return SettingsScreen(self.app, back_to=HomeScreen)
    if key == "menu":
      return MenuScreen(self.app, back_to=HomeScreen)

  def render(self):
    img = self.with_boot_chan(self.still, self.background)
    if img is self.still:
      img = img.copy() # the still is reused every frame; keep it clean
    draw_battery(img) # drawn each frame, not in draw(), so it stays current
    return img

  # everything except boot-chan and the battery, drawn once
  def draw(self):
    img = blank_screen()
    TextButton(None, "JDC35", (MARGIN, TOP_Y + 6), scale=1.2, color=YELLOW).draw(img)
    for button in self.buttons():
      button.draw(img)
    return img


# Live view with the OSD:
#
#   menu                                  batt: 4hrs
#   (back                                         3x   while zoomed)
#                                         [histogram]  (black & white only)
#                                     EV -0.7  CON 1.2
#
#                          auto              (SS / ISO only)
#                 <      SS 1/60      >      (only while adjusting)
#   AWB    SS 1/60               ISO 100        settings
#
# Tap AWB / SS / ISO to adjust it with < and >; tap it again (or the image)
# to close. SS and ISO share auto exposure: the first < or > switches to
# manual, the "auto" button switches back.
#
# B&W: histogram top right, with "EV" and "CON" (contrast) under it.
# Drag the histogram left to darken, right to brighten. In auto exposure
# that's EV compensation, 1/3 stop per EV_DRAG_PX; in manual it steps the
# shutter speed, a full stop per SS_DRAG_PX (about the same feel).
# Tap EV to reset it to 0; tap CON for its < > picker.
class PreviewScreen(Screen):
  # get_preview_frame() already waits for the next camera frame, so the loop
  # only needs to poll the GUI briefly
  frame_delay_ms = 1
  uses_camera = True
  # shutter presses this soon after the camera screen opens are ignored, so
  # the press (or a button bounce) that opened it can't also take a photo
  SHUTTER_ARM_S = 0.4
  IDLE_TIMEOUT_S = 60 # no taps / shutter presses for this long -> back to home
  EV_DRAG_PX = 24
  SS_DRAG_PX = EV_DRAG_PX * 3
  IRIS_OPEN_S = 0.35 # the iris opening after each photo

  ADJUSTABLE = ("wb", "ss", "iso", "contrast")

  def __init__(self, app):
    super().__init__(app)
    self.camera = app.camera
    self.opened_at = time.time()
    self.last_activity = time.time()
    self.self_timer_fires_at = None # set while the shutter delay counts down
    self.adjusting = None # an ADJUSTABLE key while its < > picker is open
    self.dragging = None # (start x, start value) while dragging the histogram
    self.iris_opened_at = 0 # see take_picture()

  # rebuilt on every use because the labels change with the settings
  def osd_buttons(self):
    c = self.camera
    buttons = [
      TextButton("wb", c.white_balance_display(), (MARGIN, BOTTOM_Y)),
      TextButton("ss", c.shutter_speed_display(), (150, BOTTOM_Y)),
      TextButton("iso", c.iso_display(), (465, BOTTOM_Y), align="right"),
    ]

    # while zoomed, "back" top right steps back out (5x -> 3x -> 1x) in place
    # of the battery, and "menu" is replaced by the zoom level (render()).
    # While recording there's no way off this screen: recording only happens
    # with the live view up, so stop it with the shutter first.
    if c.zoom_level > 1:
      buttons.append(TextButton("zoom_out", "back", (SCREEN_W - MARGIN, TOP_Y), align="right"))
    elif not c.recording_video:
      buttons.append(TextButton("menu", "menu", (MARGIN, TOP_Y)))

    if not c.recording_video:
      buttons.append(TextButton("settings", "settings", (SCREEN_W - MARGIN, BOTTOM_Y), align="right"))

    # B&W only, under the histogram: EV left of CON. Out of B&W, a non-zero
    # EV still shows under the battery so it isn't silently left on.
    # Manual exposure ignores EV, so it's not shown then
    label_y = HIST_Y + HIST_H + 30
    ev_right = SCREEN_W - MARGIN
    if c.bw_enabled:
      con = TextButton("contrast", c.contrast_display(), (SCREEN_W - MARGIN, label_y), align="right")
      buttons.append(con)
      ev_right = con.pos[0] - 28
    if c.auto_exposure and (c.bw_enabled or c.ev_steps):
      ev_y = label_y if c.bw_enabled else TOP_Y + 34
      buttons.append(TextButton("ev", c.ev_display(), (ev_right, ev_y), align="right"))

    if self.adjusting:
      picker_y = BOTTOM_Y - 70
      buttons += [
        TextButton("down", "<", (SCREEN_W // 2 - 170, picker_y), align="center", scale=1.6, thickness=3, padding=24),
        TextButton("up", ">", (SCREEN_W // 2 + 170, picker_y), align="center", scale=1.6, thickness=3, padding=24),
      ]

      # shutter speed and ISO share auto exposure; the first < or > leaves auto
      if self.adjusting in ("ss", "iso"):
        buttons.append(TextButton("auto", "auto", (SCREEN_W // 2, picker_y - 60), align="center", padding=18))

    return buttons

  def setting_display(self, key):
    c = self.camera
    return {"wb": c.white_balance_display, "ss": c.shutter_speed_display, "iso": c.iso_display, "contrast": c.contrast_display}[key]()

  def step_setting(self, key, delta):
    c = self.camera
    {"wb": c.step_white_balance, "ss": c.step_shutter_speed, "iso": c.step_iso, "contrast": c.step_contrast}[key](delta)

  def handle(self, event):
    self.last_activity = time.time()

    if event[0] == "shutter":
      if time.time() - self.opened_at < self.SHUTTER_ARM_S:
        return None # the press that opened this screen, or its bounce
      self.adjusting = None
      self.press_shutter()
      return None

    if event[0] == "drag" and self.dragging:
      self.drag_histogram(event[1])
      return None

    if event[0] == "release":
      self.dragging = None
      return None

    if event[0] == "tap":
      key = hit_test(self.osd_buttons(), event[1], event[2])

      if key is None and self.on_histogram(event[1], event[2]):
        self.adjusting = None
        start = self.camera.ev_steps if self.camera.auto_exposure else 0
        self.dragging = (event[1], start)
        return None

      if key == "menu":
        return MenuScreen(self.app, back_to=PreviewScreen)
      if key == "settings":
        return SettingsScreen(self.app, back_to=PreviewScreen)
      if key == "zoom_out":
        self.camera.zoom_out()
      elif key in ("down", "up"):
        self.step_setting(self.adjusting, -1 if key == "down" else 1)
      elif key == "auto":
        self.camera.set_auto_exposure(True)
      elif key == "ev":
        self.camera.set_ev_steps(0)
      elif key in self.ADJUSTABLE:
        self.adjusting = None if key == self.adjusting else key # tap again to close
      elif self.adjusting:
        self.adjusting = None # tapping the image closes the picker
      else:
        self.tap_image(event[1], event[2])

  def on_histogram(self, x, y):
    if not self.camera.bw_enabled:
      return False
    pad = 12 # finger-sized, like TextButton's tap padding
    return HIST_X - pad <= x <= HIST_X + HIST_W + pad and HIST_Y - pad <= y <= HIST_Y + HIST_H + pad

  # dragging right = brighter. Auto: EV from where the drag started.
  # Manual: one shutter speed step each time another SS_DRAG_PX is crossed
  def drag_histogram(self, x):
    start_x, start = self.dragging

    if self.camera.auto_exposure:
      self.camera.set_ev_steps(start + round((x - start_x) / self.EV_DRAG_PX))
      return

    steps = round((x - start_x) / self.SS_DRAG_PX)
    if steps != start:
      self.camera.step_shutter_speed(steps - start) # longer = brighter
      self.dragging = (start_x, steps)

  # Tapping the image (not an OSD button): see tap_zone()
  def tap_image(self, x, y):
    dx, dy = tap_zone(x, y)

    if dx == 0 and dy == 0:
      self.camera.zoom_in()
    else:
      self.camera.pan(dx, dy) # does nothing at 1x

  def press_shutter(self):
    if self.camera.video_mode:
      if not self.camera.recording_video:
        self.camera.reset_zoom() # recordings are never zoomed; don't show a stale 3x
      self.camera.toggle_video_recording()
    elif self.camera.shutter_delay_s:
      # counted down in update() so the preview keeps running meanwhile
      if self.self_timer_fires_at is None:
        self.self_timer_fires_at = time.time() + self.camera.shutter_delay_s
    else:
      self.take_picture()

  # The "photo taken" cue: the iris snaps shut, the photo is captured (the
  # live view pauses for that anyway, so the shut iris covers the pause and
  # adds no shutter lag), then render() opens it over IRIS_OPEN_S.
  def take_picture(self):
    self.app.display.show(iris(blank_screen(), 0), 1)
    self.camera.take_picture()
    self.iris_opened_at = time.time()

  def iris_openness(self):
    t = (time.time() - self.iris_opened_at) / self.IRIS_OPEN_S
    return 1 - (1 - min(1.0, t)) ** 2 # ease out: opens fast, settles gently

  def update(self):
    now = time.time()

    if self.self_timer_fires_at is not None and now >= self.self_timer_fires_at:
      self.self_timer_fires_at = None
      self.last_activity = now
      self.take_picture()

    busy = self.camera.recording_video or self.self_timer_fires_at is not None or self.adjusting or self.dragging

    if not busy and now - self.last_activity >= self.IDLE_TIMEOUT_S:
      self.camera.reset_zoom() # next time the camera opens at 1x
      return HomeScreen(self.app)

  def render(self):
    frame = self.camera.get_preview_frame()

    # measured before anything is drawn over the image
    if self.camera.bw_enabled:
      histogram(frame, HIST_X, HIST_Y, HIST_W, HIST_H)

    iris(frame, self.iris_openness()) # no-op once open; OSD stays on top

    for button in self.osd_buttons():
      selected = (button.key == self.adjusting
        or (button.key == "auto" and self.camera.auto_exposure)
        or (button.key == "ev" and (self.dragging or self.camera.ev_steps)))
      button.draw(frame, YELLOW if selected else None)

    # zoomed: zoom level top left ("back" is top right); battery top right otherwise
    if self.camera.zoom_level > 1:
      TextButton(None, self.camera.zoom_display(), (MARGIN, TOP_Y), color=YELLOW).draw(frame)
    else:
      draw_battery(frame)

    if self.adjusting:
      value = self.setting_display(self.adjusting)
      TextButton(None, value, (SCREEN_W // 2, BOTTOM_Y - 70), align="center", scale=1.0, color=YELLOW).draw(frame)

    # top centre: recording / video mode indicator
    if self.camera.recording_video:
      self.draw_recording(frame)
    elif self.camera.video_mode:
      TextButton(None, "video", (SCREEN_W // 2, TOP_Y), align="center").draw(frame)

    # frames stopped arriving: the image is the last good frame, frozen
    if self.camera.stalled:
      TextButton(None, "camera not responding", (SCREEN_W // 2, SCREEN_H // 2), align="center", color=RED).draw(frame)
    elif time.time() - self.camera.photo_failed_at < 3:
      TextButton(None, "photo failed - low memory?", (SCREEN_W // 2, SCREEN_H // 2), align="center", color=RED).draw(frame)

    if self.self_timer_fires_at is not None:
      remaining = max(1, int(self.self_timer_fires_at - time.time() + 0.999))
      TextButton(None, str(remaining), (SCREEN_W // 2, SCREEN_H // 2 + 30), align="center", scale=3, thickness=5).draw(frame)

    return frame

  # flashing red dot (on for half of each second) + elapsed time
  #   ●  REC 01:23     (1:02:03 past an hour)
  def draw_recording(self, frame):
    elapsed = time.time() - (self.camera.recording_started_at or time.time())
    minutes, seconds = divmod(int(elapsed), 60)
    hours, minutes = divmod(minutes, 60)
    clock = f"{hours}:{minutes:02d}:{seconds:02d}" if hours else f"{minutes:02d}:{seconds:02d}"

    label = TextButton(None, f"REC {clock}", (SCREEN_W // 2 + 12, TOP_Y), align="center", color=RED)
    label.draw(frame)

    if elapsed % 1 < 0.5:
      dot_x = label.pos[0] - 20
      cv2.circle(frame, (dot_x, TOP_Y - 9), 10, (0, 0, 0), -1) # outline, like the text
      cv2.circle(frame, (dot_x, TOP_Y - 9), 8, RED, -1)


# A title and a vertical list of tappable text items, with "back" top left.
# Subclasses provide items() and select(key). The shutter button always goes
# straight to the camera.
class ListScreen(Screen):
  TITLE = ""
  ITEM_START_Y = 110
  ITEM_SPACING = 58

  def __init__(self, app, back_to=None):
    super().__init__(app)
    self.back_to = back_to or HomeScreen

  def items(self):
    return [] # [(key, label), ...]

  def select(self, key):
    return None # next screen or None

  def back(self):
    return self.back_to(self.app)

  # for pages opened from this one: their "back" rebuilds this page,
  # keeping where this page itself goes back to
  def back_here(self):
    return lambda app: type(self)(app, back_to=self.back_to)

  def buttons(self):
    buttons = [TextButton("back", "back", (MARGIN, TOP_Y))]
    for i, (key, label) in enumerate(self.items()):
      buttons.append(TextButton(key, label, (40, self.ITEM_START_Y + i * self.ITEM_SPACING), scale=0.9))
    return buttons

  def handle(self, event):
    if event[0] == "shutter":
      return PreviewScreen(self.app)

    if event[0] == "tap":
      key = hit_test(self.buttons(), event[1], event[2])
      if key == "back":
        return self.back()
      if key is not None:
        return self.select(key)

  def render(self):
    img = blank_screen()
    TextButton(None, self.TITLE, (SCREEN_W // 2, TOP_Y), align="center", color=YELLOW).draw(img)
    for button in self.buttons():
      button.draw(img)
    return img


def on_off(value):
  return "on" if value else "off"


class MenuScreen(ListScreen):
  TITLE = "menu"

  def render(self):
    img = super().render()
    draw_battery(img)
    return img

  def items(self):
    c = self.app.camera
    mode = "video" if c.video_mode else "photo"
    if c.recording_video:
      mode += " (recording)"

    items = [
      ("mode", f"mode: {mode}"),
      ("gallery", "gallery"),
    ]

    # from the camera this is the way to the home screen (camera, gallery,
    # settings, menu); not needed when this menu was opened from home
    if self.back_to is not HomeScreen:
      items.append(("home", "home"))

    return items

  def select(self, key):
    if key == "mode":
      self.app.camera.toggle_video_mode() # ignored while recording
    elif key == "gallery":
      return GalleryScreen(self.app, back_to=self.back_here())
    elif key == "home":
      return HomeScreen(self.app)


class SettingsScreen(ListScreen):
  TITLE = "settings"

  def items(self):
    c = self.app.camera
    return [
      ("raw", f"RAW (+jpg): {on_off(c.raw_enabled)}"),
      ("bw", f"black & white: {on_off(c.bw_enabled)}"),
      ("timer", f"shutter delay: {c.shutter_delay_display()}"),
      ("charged", "battery charged (reset estimate)"),
      ("profile", "battery profile (start fully charged)"),
    ]

  def select(self, key):
    c = self.app.camera

    if key == "raw":
      c.toggle_raw()
    elif key == "bw":
      c.toggle_bw()
    elif key == "timer":
      c.cycle_shutter_delay() # off -> 2s -> 5s -> 10s
    elif key == "charged":
      return ChargePromptScreen(self.app, then=self.back_here())
    elif key == "profile":
      return BatteryProfileScreen(self.app) # shutter cancels it, back to home


# "Is the battery fully charged?  yes / no". Yes resets the battery estimate
# (uptime since the last charge). Shown after the boot splash once ~70% of
# the battery life is used, and from settings -> battery charged.
# then: function that builds the screen shown afterwards, either answer.
class ChargePromptScreen(Screen):
  def __init__(self, app, then):
    super().__init__(app)
    self.then = then
    self.image = self.draw()

  def buttons(self):
    y = SCREEN_H // 2 + 70
    return [
      TextButton("yes", "yes", (SCREEN_W // 2 - 90, y), align="center", scale=1.1, padding=24),
      TextButton("no", "no", (SCREEN_W // 2 + 90, y), align="center", scale=1.1, padding=24),
    ]

  def handle(self, event):
    if event[0] == "shutter":
      return PreviewScreen(self.app) # straight to the camera, nothing changed

    if event[0] == "tap":
      key = hit_test(self.buttons(), event[1], event[2])
      if key == "yes":
        uptime.mark_charged()
      if key in ("yes", "no"):
        return self.then(self.app)

  def render(self):
    return self.image

  def draw(self):
    img = blank_screen()
    TextButton(None, "Is the battery fully charged?", (SCREEN_W // 2, SCREEN_H // 2 - 50), align="center", color=YELLOW).draw(img)

    percent = uptime.remaining_percent()
    if percent is not None:
      TextButton(None, f"estimate: {percent}% left", (SCREEN_W // 2, SCREEN_H // 2 - 5), align="center", scale=0.7).draw(img)

    for button in self.buttons():
      button.draw(img)
    return img


# 2x2 thumbnail grid, newest first, paged with < >
#
#   back           1/3            <   >
#   [ thumb ]   [ thumb ]
#   [ thumb ]   [ thumb ]
class GalleryScreen(Screen):
  GRID_X = (32, 32 + thumbnails.THUMB_W + 16)
  GRID_Y = (48, 48 + thumbnails.THUMB_H + 10)

  def __init__(self, app, page=0, back_to=None):
    super().__init__(app)
    self.back_to = back_to or HomeScreen
    self.items = thumbnails.list_media()
    self.pages = thumbnails.page_count(self.items)
    self.page = min(page, self.pages - 1)
    self.image = self.draw() # only redrawn when the page changes

  def cells(self):
    # (item, x, y) for each thumbnail on the current page
    page_items = thumbnails.get_page(self.items, self.page)
    positions = [(x, y) for y in self.GRID_Y for x in self.GRID_X]
    return [(item, x, y) for item, (x, y) in zip(page_items, positions)]

  def buttons(self):
    return [
      TextButton("back", "back", (MARGIN, TOP_Y)),
      TextButton("prev", "<", (SCREEN_W - 90, TOP_Y), align="center", scale=1.0, padding=18),
      TextButton("next", ">", (SCREEN_W - 30, TOP_Y), align="center", scale=1.0, padding=18),
    ]

  def handle(self, event):
    if event[0] == "shutter":
      return PreviewScreen(self.app)

    if event[0] != "tap":
      return None

    x, y = event[1], event[2]
    key = hit_test(self.buttons(), x, y)

    if key == "back":
      return self.back_to(self.app)
    if key in ("prev", "next"):
      new_page = max(0, min(self.pages - 1, self.page + (1 if key == "next" else -1)))
      if new_page != self.page:
        self.page = new_page
        self.image = self.draw()
      return None

    for item, cx, cy in self.cells():
      if cx <= x <= cx + thumbnails.THUMB_W and cy <= y <= cy + thumbnails.THUMB_H:
        # the viewer's back returns to this gallery page with the same back_to
        # (GalleryScreen clamps the page if a delete left it empty)
        return ViewerScreen(self.app, item, lambda app: GalleryScreen(app, self.page, self.back_to))

  def render(self):
    return self.image

  def draw(self):
    img = blank_screen()

    for button in self.buttons():
      button.draw(img)

    TextButton(None, f"{self.page + 1}/{self.pages}", (SCREEN_W // 2, TOP_Y), align="center", color=YELLOW).draw(img)

    if not self.items:
      TextButton(None, "no photos yet", (SCREEN_W // 2, SCREEN_H // 2), align="center").draw(img)
      return img

    w, h = thumbnails.THUMB_W, thumbnails.THUMB_H
    for item, x, y in self.cells():
      img[y:y+h, x:x+w] = thumbnails.load(item)
      tag = "VIDEO" if item["kind"] == "video" else ("RAW" if item["raw"] else None)
      if tag:
        outlined_text(img, tag, (x + 8, y + 26), scale=0.6, color=YELLOW)

    return img


# one photo full screen (videos show their thumbnail; no playback yet)
#
#   back                          JDC35_0005      (3x while zoomed)
#
#                                     delete      (1x only)
#
# Photos zoom/pan like the camera view (see tap_zone): tap the centre to zoom
# 1x -> 3x -> 5x, the edges to pan; back zooms out before leaving. 1x uses a
# quick 1/4-size decode; the first zoom loads the full photo once (about a
# second on the Pi 3B, "loading..." meanwhile) so zoomed views are sharp
# enough to check focus. delete asks "delete JDC35_0005?  yes / no" first.
class ViewerScreen(Screen):
  def __init__(self, app, item, back_to):
    super().__init__(app)
    self.item = item
    self.back_to = back_to
    self.confirming_delete = False
    self.zoom = Zoom()
    self.full = None # full resolution photo, loaded on the first zoom
    self.loading = False # True while "loading..." is shown before the full decode
    self.loading_shown = False

    self.screen_img = thumbnails.load_for_screen(self.item) # 1x view
    self.note = None
    self.zoomable = self.screen_img is not None # photos that could be read

    if self.screen_img is None:
      self.screen_img = thumbnails.fit(thumbnails.load(self.item), SCREEN_W, SCREEN_H)
      self.note = "video playback not supported yet" if self.item["kind"] == "video" else "can't read this photo"

    self.image = self.compose()

  # the video being recorded right now is already in the gallery list;
  # deleting it would pull the file out from under ffmpeg
  def can_delete(self):
    return not (self.item["kind"] == "video" and self.app.camera.recording_video)

  def buttons(self):
    if self.confirming_delete:
      y = SCREEN_H // 2 + 50
      return [
        TextButton("yes", "yes", (SCREEN_W // 2 - 90, y), align="center", scale=1.1, color=RED, padding=24),
        TextButton("no", "no", (SCREEN_W // 2 + 90, y), align="center", scale=1.1, padding=24),
      ]

    buttons = [TextButton("back", "back", (MARGIN, TOP_Y))]
    # 1x only: while zoomed the bottom right is a pan area
    if self.can_delete() and self.zoom.level == 1:
      buttons.append(TextButton("delete", "delete", (SCREEN_W - MARGIN, BOTTOM_Y), align="right", color=RED))
    return buttons

  def handle(self, event):
    if event[0] == "shutter":
      return PreviewScreen(self.app)

    if event[0] != "tap" or self.loading:
      return None

    x, y = event[1], event[2]
    key = hit_test(self.buttons(), x, y)

    if self.confirming_delete:
      if key == "yes" and self.can_delete():
        thumbnails.delete_media(self.item)
        return self.back_to(self.app)
      self.confirming_delete = False # "no", or a tap anywhere else
      return None

    if key == "back":
      if self.zoom.level == 1:
        return self.back_to(self.app)
      self.zoom.zoom_out()
    elif key == "delete":
      self.confirming_delete = True
      return None
    elif self.zoomable:
      dx, dy = tap_zone(x, y)
      if dx == 0 and dy == 0:
        if self.full is None:
          self.loading = True # decoded in update() once "loading..." is on screen
          self.loading_shown = False
        else:
          self.zoom.zoom_in()
      else:
        self.zoom.pan(dx, dy)

    self.image = self.compose()

  def update(self):
    if not self.loading:
      return None

    # App calls update() then shows render(): let "loading..." be drawn once
    # before the decode blocks the loop
    if not self.loading_shown:
      self.loading_shown = True
      return None

    self.full = cv2.imread(self.item["path"], cv2.IMREAD_COLOR)
    if self.full is None:
      self.full = self.screen_img # unreadable at full size: zoom the 1x image instead

    self.loading = False
    self.zoom.zoom_in()
    self.image = self.compose()

  def render(self):
    if not self.confirming_delete:
      return self.image

    img = (self.image * 0.35).astype(self.image.dtype) # dim the photo behind the question
    TextButton(None, f"delete {self.item['name']}?", (SCREEN_W // 2, SCREEN_H // 2 - 20), align="center", scale=1.0).draw(img)
    for button in self.buttons():
      button.draw(img)
    return img

  # redrawn only when the view changes (zoom, pan, loading), not every frame
  def compose(self):
    if self.zoom.level == 1:
      img = self.screen_img.copy()
    else:
      h, w = self.full.shape[:2]
      x, y, cw, ch = self.zoom.crop((0, 0, w, h))
      img = thumbnails.fit(self.full[y:y+ch, x:x+cw], SCREEN_W, SCREEN_H)

    for button in self.buttons():
      button.draw(img)

    if self.zoom.level > 1:
      TextButton(None, self.zoom.display(), (SCREEN_W - MARGIN, TOP_Y), align="right", color=YELLOW).draw(img)
    else:
      TextButton(None, self.item["name"], (SCREEN_W - MARGIN, TOP_Y), align="right", scale=0.6).draw(img)

    if self.note:
      TextButton(None, self.note, (SCREEN_W // 2, BOTTOM_Y), align="center", scale=0.7, color=YELLOW).draw(img)

    if self.loading:
      img = (img * 0.5).astype(img.dtype)
      TextButton(None, "loading...", (SCREEN_W // 2, SCREEN_H // 2), align="center", scale=1.0).draw(img)

    return img


# Battery life profile: alternates 1 min of live preview with 1 min of
# preview off until the battery dies. Cron counts uptime minutes meanwhile,
# and at the next boot battery/uptime.py stores the uptime reached as
# max_uptime_minutes. Start fully charged, from settings or with
# `python main.py --battery-profile`. Pressing the shutter cancels it.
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

  # the camera is really off in the "off" phase, as it is on the menus
  @property
  def uses_camera(self):
    return self.preview_on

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
    text(frame, 'shutter = cancel', (20, 110))
    return frame
