import cv2
from ui.drawing import FONT, WHITE

# extra space around text that still counts as a tap, finger-sized
TAP_PADDING = 12

def text_size(string, scale, thickness=2):
  (w, h), baseline = cv2.getTextSize(string, FONT, scale, thickness)
  return w, h, baseline

# Text drawn with a dark outline so it stays readable over any camera image
def outlined_text(img, string, pos, scale=0.8, color=WHITE, thickness=2):
  cv2.putText(img, string, pos, FONT, scale, (0, 0, 0), thickness + 3, cv2.LINE_AA)
  cv2.putText(img, string, pos, FONT, scale, color, thickness, cv2.LINE_AA)

# A text label that can be tapped (no icons for now).
#   anchor = (x, y) of the text baseline; align "left" puts the text's left
#   edge at x, "right" puts its right edge at x, "center" centres it on x
class TextButton:
  def __init__(self, key, label, anchor, align="left", scale=0.8, color=WHITE, thickness=2, padding=TAP_PADDING):
    self.key = key # what the screen checks when it's tapped
    self.label = label
    self.scale = scale
    self.color = color
    self.thickness = thickness

    w, h, baseline = text_size(label, scale, thickness)
    x, y = anchor

    if align == "right":
      x -= w
    elif align == "center":
      x -= w // 2

    self.pos = (x, y)
    self.rect = (
      x - padding,
      y - h - padding,
      x + w + padding,
      y + baseline + padding
    )

  def hit(self, x, y):
    x1, y1, x2, y2 = self.rect
    return x1 <= x <= x2 and y1 <= y <= y2

  def draw(self, img, color=None):
    outlined_text(img, self.label, self.pos, self.scale, color or self.color, self.thickness)

def hit_test(buttons, x, y):
  for button in buttons:
    if button.hit(x, y):
      return button.key
  return None
