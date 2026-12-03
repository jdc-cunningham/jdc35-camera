# Digital zoom + pan state, shared by the camera view (as a ScalerCrop) and
# the gallery's photo viewer (as a crop of the loaded photo).
#
# Zooming keeps the current centre, so 3x -> 5x goes deeper into what's on
# screen; panning moves half the visible width/height and stops at the edge.

ZOOM_LEVELS = [1, 3, 5]

class Zoom:
  def __init__(self, levels=ZOOM_LEVELS):
    self.levels = levels
    self.reset()

  def reset(self):
    self.level = self.levels[0]
    self.center = [0.5, 0.5] # centre of the view, 0-1 across the full frame

  def zoom_in(self):
    self.step(1)

  def zoom_out(self):
    self.step(-1)
    if self.level == self.levels[0]:
      self.center = [0.5, 0.5]

  def step(self, delta):
    i = self.levels.index(self.level) + delta
    self.level = self.levels[max(0, min(len(self.levels) - 1, i))]
    self.clamp()

  # dx / dy are -1, 0 or 1
  def pan(self, dx, dy):
    if self.level == 1:
      return
    step = 0.5 / self.level
    self.center[0] += dx * step
    self.center[1] += dy * step
    self.clamp()

  # keep the zoomed view inside the frame
  def clamp(self):
    half = 0.5 / self.level
    self.center = [min(max(c, half), 1 - half) for c in self.center]

  # the view as (x, y, width, height) inside full_frame (x, y, width, height)
  def crop(self, full_frame):
    fx, fy, fw, fh = full_frame
    w, h = fw / self.level, fh / self.level
    x = fx + self.center[0] * fw - w / 2
    y = fy + self.center[1] * fh - h / 2
    return (int(round(x)), int(round(y)), int(round(w)), int(round(h)))

  def display(self):
    return f"{self.level}x"
