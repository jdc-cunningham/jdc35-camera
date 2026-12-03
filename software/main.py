#!/usr/bin/env -S python

# On the Pi. For developing on a PC without the camera hardware, use dev.py.

import faulthandler
import queue
import signal
import sys
from camera.camera import Camera

# Debugging a frozen UI: `sudo pkill -USR1 -f main.py` prints where every
# thread is right now (file + line) to the log, without stopping the app.
# See it with `journalctl -u jdc35-camera -n 80`
faulthandler.register(signal.SIGUSR1, all_threads=True)
from gallery.thumbnails import ThumbnailService
from interface.button import Button
from ui.app import App
from ui.display import WindowDisplay

events = queue.Queue()
camera = Camera()
ThumbnailService().start() # background: thumbnails for media that has none

# --battery-profile: run the battery life profile instead of the home screen
app = App(camera, events, battery_profile="--battery-profile" in sys.argv)
button = Button(events)
display = WindowDisplay(events)
app.attach_display(display)

try:
  app.run()
except KeyboardInterrupt:
  pass
finally:
  if camera.recording_video:
    camera.stop_video_recording() # let ffmpeg finish the .mp4
  camera.wait_for_saves() # finish writing any photos still in progress
  display.close()
