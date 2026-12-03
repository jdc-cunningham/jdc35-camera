import os
from database import db
from paths import MEDIA_DIR

# Photos and videos share one counter (JDC35_0001.jpg, JDC35_0002.mp4, ...)
# kept in the database, so numbers survive reboots and never repeat. Skips
# any number whose files already exist, in case the database was reset.
# Returns the path without extension. Shared by Camera and FakeCamera.
def next_media_base():
  os.makedirs(MEDIA_DIR, exist_ok=True)

  while True:
    n = db.increment(db.MEDIA_COUNTER)
    file_base = os.path.join(MEDIA_DIR, f"JDC35_{n:04d}")

    if not any(os.path.exists(file_base + ext) for ext in (".jpg", ".dng", ".mp4")):
      return file_base
