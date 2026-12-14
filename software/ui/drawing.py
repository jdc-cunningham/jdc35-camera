import cv2
import math
import numpy as np
import os
import time
from threading import Thread

SCREEN_W = 640
SCREEN_H = 480
FONT = cv2.FONT_HERSHEY_SIMPLEX

YELLOW = (0, 255, 255) # BGR
WHITE = (255, 255, 255)

# software/images, found relative to this file instead of a hardcoded /home/pi path
IMAGES_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "images")

def blank_screen():
  # 3-channel BGR, same format as camera frames
  return np.zeros((SCREEN_H, SCREEN_W, 3), dtype=np.uint8)

# Brightness histogram of img, drawn onto img in a box at (x, y), w x h:
# dark tones on the left, bright on the right, bar height = share of pixels.
# The end bins (pure black / pure white) turn red once HISTOGRAM_CLIP_SHARE
# of the image is in them, i.e. detail is being clipped there.
# Counted on a 160x120 copy, which keeps the shape, and drawn as a single
# filled outline, to stay around 1-2 ms a frame on the Pi 3B.
HISTOGRAM_BINS = 64
HISTOGRAM_CLIP = (0, 0, 255) # BGR red
HISTOGRAM_CLIP_SHARE = 0.005

def histogram(img, x, y, w, h):
  small = cv2.resize(img, (160, 120), interpolation=cv2.INTER_NEAREST)
  grey = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
  counts = cv2.calcHist([grey], [0], None, [HISTOGRAM_BINS], [0, 256]).ravel()
  # scaled to the tallest of the middle bins: the clipped end bins can be
  # huge (a black sky, blown highlights) and would flatten the rest, so they
  # just reach the top instead
  peak = max(1.0, float(counts[1:-1].max()) * 1.1)
  heights = (np.minimum(1.0, counts / peak) * (h - 4)).astype(np.int32)

  # darkened see-through box so the bars read over any scene
  box = img[y:y+h, x:x+w]
  cv2.convertScaleAbs(box, box, alpha=0.35)
  for q in (1, 2, 3): # quarter lines: shadows / mids / highlights
    gx = x + w * q // 4
    cv2.line(img, (gx, y), (gx, y + h - 1), (70, 70, 70), 1)

  # bin i spans lefts[i]..lefts[i+1]; the outline steps along the bin tops
  base = y + h - 2
  lefts = x + 1 + (np.arange(HISTOGRAM_BINS + 1) * (w - 2) // HISTOGRAM_BINS)
  tops = base - heights
  outline = np.empty((HISTOGRAM_BINS * 2 + 2, 2), dtype=np.int32)
  outline[0] = (lefts[0], base)
  outline[1:-1:2, 0] = lefts[:-1]
  outline[2:-1:2, 0] = lefts[1:] - 1
  outline[1:-1, 1] = np.repeat(tops, 2)
  outline[-1] = (lefts[-1] - 1, base)
  cv2.fillPoly(img, [outline], WHITE)

  total = max(1.0, float(counts.sum()))
  for i in (0, HISTOGRAM_BINS - 1):
    if heights[i] and counts[i] / total >= HISTOGRAM_CLIP_SHARE:
      cv2.rectangle(img, (int(lefts[i]), int(tops[i])), (int(lefts[i + 1]) - 1, base), HISTOGRAM_CLIP, -1)

  cv2.rectangle(img, (x, y), (x + w - 1, y + h - 1), (160, 160, 160), 1)
  return img

def text(img, string, pos, scale=0.8, color=WHITE, thickness=2):
  cv2.putText(img, string, pos, FONT, scale, color, thickness, cv2.LINE_AA)

# A lens iris drawn over img, the "photo taken" cue (the camera makes no
# sound). openness 0 = shut, 1 = fully open (nothing drawn). The aperture is
# a hexagon that turns as it opens, and each blade's edge carries on from a
# corner of the hexagon out to the screen edge: the classic pinwheel look.
IRIS_BLADES = 6
IRIS_COLOR = (28, 28, 28)
IRIS_EDGE = (90, 90, 90)
IRIS_MAX_R = math.hypot(SCREEN_W, SCREEN_H) / 2 + 40 # past the corners

def iris(img, openness):
  if openness >= 1:
    return img

  cx, cy = SCREEN_W / 2, SCREEN_H / 2
  r = IRIS_MAX_R * max(0.0, openness)
  turn = (1 - openness) * math.pi / 3 # rotates one blade's width while closing
  corners = [
    (cx + r * math.cos(turn + i * 2 * math.pi / IRIS_BLADES),
     cy + r * math.sin(turn + i * 2 * math.pi / IRIS_BLADES))
    for i in range(IRIS_BLADES)
  ]

  # blades everywhere except the hexagon opening
  aperture = np.array(corners, dtype=np.int32)
  mask = np.zeros(img.shape[:2], dtype=np.uint8)
  cv2.fillConvexPoly(mask, aperture, 255)
  img[mask == 0] = IRIS_COLOR

  # blade edges: from each corner along the hexagon side, out past the screen
  for i in range(IRIS_BLADES):
    x1, y1 = corners[i]
    x2, y2 = corners[(i + 1) % IRIS_BLADES]
    angle = turn + (i + 0.5) * 2 * math.pi / IRIS_BLADES + math.pi / 2 # side direction
    if r > 1:
      angle = math.atan2(y2 - y1, x2 - x1)
    far = (int(x1 - math.cos(angle) * 2 * IRIS_MAX_R), int(y1 - math.sin(angle) * 2 * IRIS_MAX_R))
    cv2.line(img, (int(x1), int(y1)), far, IRIS_EDGE, 2, cv2.LINE_AA)

  return img

# a transparent PNG loaded once and pre-split into colour and alpha, so
# drawing it is a single vectorised blend
class Overlay:
  def __init__(self, path):
    img = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    self.rgba = img
    self.bgr = img[:, :, :3].astype(np.float32)
    self.alpha = img[:, :, 3:4].astype(np.float32) / 255.0

  def draw(self, base_img, x, y):
    h, w = self.alpha.shape[:2]
    roi = base_img[y:y+h, x:x+w].astype(np.float32)
    base_img[y:y+h, x:x+w] = (self.alpha * self.bgr + (1.0 - self.alpha) * roi).astype(np.uint8)
    return base_img


# A transparent image swaying back and forth around its centre:
# 0 -> +degrees (counter-clockwise) -> 0 -> -degrees (clockwise) -> 0,
# easing at each end (sine), one full sway every period_s seconds.
#
# All frames are rotated once, in a background thread, and stored
# premultiplied, so drawing a frame is two OpenCV SIMD ops (~1-2 ms on the
# Pi 3B) over whatever background the screen has. Until the frames are
# ready, `ready` is False and screens show the still image instead.
class SwayAnimation:
  def __init__(self, overlay, x, y, degrees=10, period_s=3.5, frame_count=40):
    self.overlay = overlay
    self.x, self.y = x, y
    self.degrees = degrees
    self.period_s = period_s
    self.frame_count = frame_count
    self.frames = None # [(premultiplied BGR, 255 - alpha as 3 channels), ...]

  @property
  def ready(self):
    return self.frames is not None

  def start(self):
    Thread(target=self.render_frames, daemon=True).start()

  def render_frames(self):
    rgba = self.overlay.rgba
    h, w = rgba.shape[:2]

    # room for the corners at the largest angle, so nothing gets clipped
    a = math.radians(self.degrees)
    pad_x = math.ceil((w * math.cos(a) + h * math.sin(a) - w) / 2) + 2
    pad_y = math.ceil((w * math.sin(a) + h * math.cos(a) - h) / 2) + 2
    canvas = cv2.copyMakeBorder(rgba, pad_y, pad_y, pad_x, pad_x, cv2.BORDER_CONSTANT, value=(0, 0, 0, 0))
    ch, cw = canvas.shape[:2]

    # where the canvas sits on screen, cropped to the screen edges
    left, top = self.x - pad_x, self.y - pad_y
    x1, y1 = max(0, left), max(0, top)
    x2, y2 = min(SCREEN_W, left + cw), min(SCREEN_H, top + ch)
    crop = (slice(y1 - top, y2 - top), slice(x1 - left, x2 - left))
    self.region = (slice(y1, y2), slice(x1, x2))

    frames = []
    for i in range(self.frame_count):
      angle = self.degrees * math.sin(2 * math.pi * i / self.frame_count) # + = counter-clockwise
      m = cv2.getRotationMatrix2D((cw / 2, ch / 2), angle, 1.0)
      rotated = cv2.warpAffine(canvas, m, (cw, ch), flags=cv2.INTER_LINEAR,
                               borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))[crop]

      alpha = rotated[:, :, 3:4].astype(np.float32) / 255.0
      premultiplied = (rotated[:, :, :3].astype(np.float32) * alpha).astype(np.uint8)
      inverse_alpha = np.repeat(255 - rotated[:, :, 3:4], 3, axis=2)
      frames.append((premultiplied, inverse_alpha))

    self.frames = frames # assigned last, so screens only ever see a complete set

  # blends the frame for time t onto img (img must be SCREEN_H x SCREEN_W BGR)
  def draw(self, img, t=None):
    t = time.time() if t is None else t
    index = int((t % self.period_s) / self.period_s * self.frame_count) % self.frame_count
    premultiplied, inverse_alpha = self.frames[index]

    roi = img[self.region]
    img[self.region] = cv2.add(premultiplied, cv2.multiply(roi, inverse_alpha, scale=1 / 255))
    return img
