import cv2
import math
import numpy as np
import os
import re
import time
from threading import Thread
from paths import MEDIA_DIR, THUMBNAIL_DIR

# 2x2 grid on the 640x480 screen, leaving ~50 px for a page/nav bar
THUMB_W = 280
THUMB_H = 210
PER_PAGE = 4

# only media named by the counter; older epoch-named files are ignored
NAME_RE = re.compile(r"^JDC35_(\d+)\.(jpg|mp4)$")

# thumbnails/JDC35_0001.jpg for both JDC35_0001.jpg and JDC35_0001.mp4
def thumb_path(name):
  return os.path.join(THUMBNAIL_DIR, name + ".jpg")

# scale to fit THUMB_W x THUMB_H keeping the aspect ratio, padded with black
# (16:9 videos get bars top and bottom)
def fit(img):
  if img.ndim == 2: # B&W photos are saved single channel
    img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)

  h, w = img.shape[:2]
  scale = min(THUMB_W / w, THUMB_H / h)
  new_w, new_h = max(1, int(w * scale)), max(1, int(h * scale))
  small = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_AREA)

  out = np.zeros((THUMB_H, THUMB_W, 3), dtype=np.uint8)
  x, y = (THUMB_W - new_w) // 2, (THUMB_H - new_h) // 2
  out[y:y+new_h, x:x+new_w] = small
  return out

def write_thumbnail(name, img):
  os.makedirs(THUMBNAIL_DIR, exist_ok=True)
  path = thumb_path(name)
  # write then rename, so the gallery never reads a half-written file
  tmp = path + ".tmp.jpg"
  cv2.imwrite(tmp, fit(img), [cv2.IMWRITE_JPEG_QUALITY, 85])
  os.replace(tmp, path)

# for new media: the full image is already in memory, no need to re-read it
# file_base is the path without extension, e.g. .../JDC35_0001
def make_from_array(file_base, img):
  write_thumbnail(os.path.basename(file_base), img)

# for existing media without a thumbnail (backfill / on demand)
def make_from_file(name, kind):
  path = os.path.join(MEDIA_DIR, f"{name}.{kind_ext(kind)}")

  if kind == "photo":
    # libjpeg decodes straight to 1/8 size (4056x3040 -> 507x380), which is
    # much faster than decoding all 12 MP and shrinking afterwards
    img = cv2.imread(path, cv2.IMREAD_REDUCED_COLOR_8)
  else:
    cap = cv2.VideoCapture(path)
    ok, img = cap.read() # first frame
    cap.release()
    if not ok:
      img = None

  if img is None:
    return False

  write_thumbnail(name, img)
  return True

def kind_ext(kind):
  return "jpg" if kind == "photo" else "mp4"

# newest first
def list_media():
  items = []

  if not os.path.isdir(MEDIA_DIR):
    return items

  for entry in os.scandir(MEDIA_DIR):
    match = NAME_RE.match(entry.name)
    if not match:
      continue

    name = entry.name.rsplit(".", 1)[0]
    kind = "photo" if match.group(2) == "jpg" else "video"
    items.append({
      "number": int(match.group(1)),
      "name": name,
      "kind": kind,
      "path": entry.path,
      "raw": kind == "photo" and os.path.exists(os.path.join(MEDIA_DIR, name + ".dng")),
      "thumb": thumb_path(name)
    })

  items.sort(key=lambda item: item["number"], reverse=True)
  return items

def page_count(items):
  return max(1, math.ceil(len(items) / PER_PAGE))

# page is 0-based; returns up to PER_PAGE items
def get_page(items, page):
  start = page * PER_PAGE
  return items[start:start + PER_PAGE]

_placeholder = None

# the thumbnail image for one item; makes it on the spot if the backfill
# hasn't got to it yet, or a grey placeholder if the media can't be read
def load(item):
  global _placeholder

  # check first: imread on a missing file logs a warning every time
  if os.path.exists(item["thumb"]):
    img = cv2.imread(item["thumb"])
    if img is not None:
      return img

  if make_from_file(item["name"], item["kind"]):
    img = cv2.imread(item["thumb"])
    if img is not None:
      return img

  if _placeholder is None:
    _placeholder = np.full((THUMB_H, THUMB_W, 3), 60, dtype=np.uint8)
  return _placeholder.copy()


# Creates missing thumbnails in the background at startup (e.g. media from
# before thumbnails existed). New media gets its thumbnail when it's saved.
class ThumbnailService:
  def start(self):
    os.makedirs(THUMBNAIL_DIR, exist_ok=True)
    Thread(target=self.backfill, daemon=True).start()

  def backfill(self):
    for item in list_media(): # newest first, so the first gallery page is ready soonest
      if os.path.exists(item["thumb"]):
        continue

      try:
        if not make_from_file(item["name"], item["kind"]):
          print("thumbnail failed:", item["name"])
      except Exception as e:
        print("thumbnail failed:", item["name"], e)

      time.sleep(0.05) # leave CPU for the preview
