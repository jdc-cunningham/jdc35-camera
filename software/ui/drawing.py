import cv2
import numpy as np
import os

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
    self.bgr = img[:, :, :3].astype(np.float32)
    self.alpha = img[:, :, 3:4].astype(np.float32) / 255.0

  def draw(self, base_img, x, y):
    h, w = self.alpha.shape[:2]
    roi = base_img[y:y+h, x:x+w].astype(np.float32)
    base_img[y:y+h, x:x+w] = (self.alpha * self.bgr + (1.0 - self.alpha) * roi).astype(np.uint8)
    return base_img
