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

def text(img, string, pos, scale=0.8, color=WHITE, thickness=2):
  cv2.putText(img, string, pos, FONT, scale, color, thickness, cv2.LINE_AA)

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
