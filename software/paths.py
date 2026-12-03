import os

# shared locations, found relative to this file instead of hardcoding /home/pi
SOFTWARE_DIR = os.path.dirname(os.path.abspath(__file__))

# media + database live here; dev.py points it at dev_output/ so PC test runs
# never mix with real photos
DATA_DIR = os.environ.get("JDC35_DATA_DIR", os.path.join(SOFTWARE_DIR, "camera"))

MEDIA_DIR = os.path.join(DATA_DIR, "captured_media")
THUMBNAIL_DIR = os.path.join(MEDIA_DIR, "thumbnails")
DB_PATH = os.path.join(DATA_DIR, "jdc35.db")
