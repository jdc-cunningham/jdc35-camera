import cv2
import numpy as np
import time
from camera import naming
from gallery import thumbnails

# Stand-in for Camera when developing on a PC (see dev.py): no picamera2.
# Has the attributes/methods the screens use; add more here as new screens
# start calling them. Photos and videos are real (small) files, so the
# counter, database and thumbnails run for real.
class FakeCamera:
  FPS = 30
  PHOTO_SIZE = (2028, 1520) # smaller than the real 4056x3040 to keep saves fast

  def __init__(self):
    self.video_mode = False
    self.recording_video = False
    self.shutter_delay_on = False
    self.raw_enabled = False
    self.bw_enabled = False
    self.started = time.time()
    self.last_frame_at = 0
    self.writer = None

    # static background drawn once; a ball moves over it so redraws are visible
    gradient = np.linspace(40, 160, 640, dtype=np.uint8)
    self.background = np.dstack([
      np.tile(gradient, (480, 1)),
      np.full((480, 640), 90, dtype=np.uint8),
      np.tile(gradient[::-1], (480, 1))
    ])

  # same contract as Camera: waits for the next frame (~30 fps) and returns a
  # new 640x480 BGR array the screen may draw on
  def get_preview_frame(self):
    wait = self.last_frame_at + 1 / self.FPS - time.time()
    if wait > 0:
      time.sleep(wait)
    self.last_frame_at = time.time()

    frame = self.render_scene()

    if self.writer is not None:
      self.writer.write(frame) # before the screen draws REC etc. on it

    return frame

  def render_scene(self):
    t = time.time() - self.started
    frame = self.background.copy()
    x = int(320 + 220 * np.sin(t * 1.3))
    y = int(240 + 140 * np.sin(t * 2.1))
    cv2.circle(frame, (x, y), 40, (255, 255, 255), -1)
    cv2.putText(frame, "FAKE CAMERA", (200, 460), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2, cv2.LINE_AA)

    if self.bw_enabled:
      frame = cv2.cvtColor(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)

    return frame

  def take_picture(self):
    file_base = naming.next_media_base()
    img = cv2.resize(self.render_scene(), self.PHOTO_SIZE)
    cv2.imwrite(file_base + ".jpg", img)
    thumbnails.make_from_array(file_base, img)
    print("fake photo:", file_base + ".jpg")

  def toggle_video_mode(self):
    if not self.recording_video:
      self.video_mode = not self.video_mode

  def toggle_video_recording(self):
    if self.recording_video:
      self.stop_video_recording()
    else:
      self.start_video_recording()

  # records the fake preview frames at 640x480 (the real one is 1080p)
  def start_video_recording(self):
    file_base = naming.next_media_base()
    self.writer = cv2.VideoWriter(file_base + ".mp4", cv2.VideoWriter_fourcc(*"mp4v"), self.FPS, (640, 480))
    thumbnails.make_from_array(file_base, self.render_scene())
    self.recording_video = True
    print("fake recording:", file_base + ".mp4")

  def stop_video_recording(self):
    if self.writer is not None:
      self.writer.release()
      self.writer = None
    self.recording_video = False
    print("fake recording stopped")

  def wait_for_saves(self):
    pass # fake saves are synchronous
