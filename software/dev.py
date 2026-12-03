#!/usr/bin/env python

# Run the camera UI on a PC: fake camera, no GPIO, screens saved as PNGs.
#
#   python dev.py                    interactive window; click = tap,
#                                    Enter/space = shutter, p = snapshot, q = quit
#   python dev.py --headless "wait:6, snap, shutter, wait:1, snap"
#                                    no window; runs the script and quits
#   python dev.py --battery-profile  start in the battery profile screen
#
# Output (gitignored): dev_output/screens/ (latest.png + one PNG per screen
# change), dev_output/data/ (fake media, thumbnails, database)
#
# Needs: pip install opencv-python numpy

import os
import sys

SOFTWARE_DIR = os.path.dirname(os.path.abspath(__file__))
DEV_OUTPUT = os.path.join(SOFTWARE_DIR, "dev_output")

# must be set before anything imports paths.py
os.environ["JDC35_DATA_DIR"] = os.path.join(DEV_OUTPUT, "data")

import queue
from camera.fake_camera import FakeCamera
from gallery.thumbnails import ThumbnailService
from ui.app import App
from ui.display import DevWindowDisplay, HeadlessDisplay

events = queue.Queue()
camera = FakeCamera()
ThumbnailService().start()
app = App(camera, events, battery_profile="--battery-profile" in sys.argv)

snapshot_dir = os.path.join(DEV_OUTPUT, "screens")

if "--headless" in sys.argv:
  script_index = sys.argv.index("--headless") + 1
  script = sys.argv[script_index] if script_index < len(sys.argv) else "wait:6, snap"
  display = HeadlessDisplay(events, snapshot_dir, script)
else:
  display = DevWindowDisplay(events, snapshot_dir)

app.attach_display(display)
print("[dev] rendered screens (UI states, not photos) are saved to", snapshot_dir)

try:
  app.run()
except KeyboardInterrupt:
  pass
finally:
  if camera.recording_video:
    camera.stop_video_recording()
  display.close()
