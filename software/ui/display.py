import cv2
import os
import time
from interface.touch import Touch

# Where App's frames go. App only calls show(), screen_changed() and close(),
# so the same screens run on the Pi, in a PC window, or with no window at all.

# The real screen: fullscreen OpenCV window under X on the Pi
class WindowDisplay:
  def __init__(self, events, window_name="OpenCV GUI", fullscreen=True):
    self.window_name = window_name

    if fullscreen:
      cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
      cv2.setWindowProperty(window_name, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN) # hide GUI window border and menu buttons
    else:
      cv2.namedWindow(window_name, cv2.WINDOW_AUTOSIZE) # 1:1 pixels, so click = tap coordinates

    self.touch = Touch(events)
    cv2.setMouseCallback(window_name, self.touch.handle_touch)

  # returns the key pressed (or -1); also delivers touch callbacks
  def show(self, img, delay_ms):
    cv2.imshow(self.window_name, img)
    return cv2.waitKey(delay_ms)

  def screen_changed(self, screen):
    pass

  def close(self):
    cv2.destroyAllWindows()


# Saves rendered screens as PNGs:
#   latest.png             - whatever is on screen now (refreshed ~4x/s)
#   0001_HomeScreen.png    - one per screen change, plus manual/scripted snaps
class Snapshots:
  LATEST_EVERY_S = 0.25

  def __init__(self, folder):
    self.folder = folder
    os.makedirs(folder, exist_ok=True)

    # each run starts numbering at 0001, so clear the previous run's PNGs
    for name in os.listdir(folder):
      if name.endswith(".png"):
        os.remove(os.path.join(folder, name))

    self.count = 0
    self.latest_saved_at = 0
    self.pending_label = None

  def write(self, name, img):
    path = os.path.join(self.folder, name)
    tmp = path + ".tmp.png" # write then rename so a viewer never sees half a file
    cv2.imwrite(tmp, img)
    try:
      os.replace(tmp, path)
    except PermissionError:
      # Windows: an image viewer has the file open. Skip this update rather
      # than crash; latest.png is rewritten a moment later anyway
      pass

  # saves the rendered screen as a numbered PNG (not a camera photo)
  def snap(self, img, label, message="screen saved"):
    self.count += 1
    name = f"{self.count:04d}_{label}.png"
    self.write(name, img)
    print(f"[dev] {message}: {name}")

  def frame(self, img):
    if self.pending_label:
      self.snap(img, self.pending_label, f"now showing {self.pending_label}, rendered to")
      self.pending_label = None

    if time.time() - self.latest_saved_at >= self.LATEST_EVERY_S:
      self.write("latest.png", img)
      self.latest_saved_at = time.time()


# PC development: normal window + keyboard, and screens saved to a folder
#   Enter / space / s = shutter button, p = snapshot, q / Esc = quit
#   mouse click = tap
class DevWindowDisplay(WindowDisplay):
  def __init__(self, events, snapshot_dir):
    super().__init__(events, window_name="JDC35 (dev)", fullscreen=False)
    self.events = events
    self.snapshots = Snapshots(snapshot_dir)

  def show(self, img, delay_ms):
    self.snapshots.frame(img)
    key = super().show(img, delay_ms) & 0xFF

    # the window's close button destroys the window, but the next imshow
    # would quietly open a new one, so treat a closed window as quit
    if cv2.getWindowProperty(self.window_name, cv2.WND_PROP_VISIBLE) < 1:
      raise KeyboardInterrupt

    if key in (13, 10, ord(" "), ord("s")): # Enter is 13 on Windows, 10 on Linux
      self.events.put(("shutter",))
    elif key == ord("p"):
      self.snapshots.snap(img, "manual")
    elif key in (ord("q"), 27):
      raise KeyboardInterrupt

    return key

  def screen_changed(self, screen):
    self.snapshots.pending_label = type(screen).__name__


# No window: runs a script of inputs and saves the screens, e.g.
#   "wait:6, snap, shutter, wait:1, snap, tap:100:200, wait:1, snap"
# Steps: wait:<seconds>, shutter, tap:<x>:<y>, snap,
#   drag:<x1>:<y1>:<x2>:<y2> (finger down, moved across in 10 steps, up).
# Quits when the script ends.
class HeadlessDisplay:
  def __init__(self, events, snapshot_dir, script):
    self.events = events
    self.snapshots = Snapshots(snapshot_dir)
    self.steps = [step.strip() for step in script.split(",") if step.strip()]
    self.wait_until = 0

  def show(self, img, delay_ms):
    self.snapshots.frame(img)

    while self.steps and time.time() >= self.wait_until:
      step = self.steps.pop(0)
      parts = step.split(":")

      if parts[0] == "wait":
        self.wait_until = time.time() + float(parts[1])
      elif parts[0] == "shutter":
        self.events.put(("shutter",))
      elif parts[0] == "tap":
        self.events.put(("tap", int(parts[1]), int(parts[2])))
      elif parts[0] == "drag":
        x1, y1, x2, y2 = (int(p) for p in parts[1:5])
        self.events.put(("tap", x1, y1))
        for i in range(1, 11):
          self.events.put(("drag", x1 + (x2 - x1) * i // 10, y1 + (y2 - y1) * i // 10))
        self.events.put(("release", x2, y2))
      elif parts[0] == "snap":
        self.snapshots.snap(img, "snap")
      else:
        print("unknown script step:", step)

    if not self.steps and time.time() >= self.wait_until:
      raise KeyboardInterrupt # script finished

    time.sleep(delay_ms / 1000)
    return -1

  def screen_changed(self, screen):
    self.snapshots.pending_label = type(screen).__name__

  def close(self):
    pass
