import cv2
import numpy as np
import time
from camera import naming
from camera.settings import CameraSettings
from gallery import thumbnails

# Stand-in for Camera when developing on a PC (see dev.py): no picamera2.
# Settings (shutter speed, ISO, WB, toggles) are the real shared code from
# camera/settings.py; only B&W visibly changes the fake image. Add methods
# here as new screens start calling them. Photos and videos are real (small)
# files, so the counter, database and thumbnails run for real.
class FakeCamera(CameraSettings):
  FPS = 30
  PHOTO_SIZE = (2028, 1520) # smaller than the real 4056x3040 to keep saves fast

  def __init__(self):
    self.recording_video = False
    self.init_settings()
    self.started = time.time()
    self.last_frame_at = 0
    self.writer = None
    self.stalled = False # the real Camera sets this when frames stop arriving
    self.streaming = False # started/stopped by the App, like the real camera
    self.photo_failed_at = 0 # and this when a photo capture fails

    # static background drawn once; a ball moves over it so redraws are visible
    gradient = np.linspace(40, 160, 640, dtype=np.uint8)
    self.background = np.dstack([
      np.tile(gradient, (480, 1)),
      np.full((480, 640), 90, dtype=np.uint8),
      np.tile(gradient[::-1], (480, 1))
    ])

  # same calls as Camera so the App's start/stop on screen changes works in dev
  def start_streaming(self):
    if not self.streaming:
      print("[dev] camera started")
    self.streaming = True

  def stop_streaming(self):
    if self.streaming and not self.recording_video:
      print("[dev] camera stopped")
      self.streaming = False

  # same contract as Camera: waits for the next frame (~30 fps) and returns a
  # new 640x480 BGR array the screen may draw on
  def get_preview_frame(self):
    wait = self.last_frame_at + 1 / self.FPS - time.time()
    if wait > 0:
      time.sleep(wait)
    self.last_frame_at = time.time()

    frame = self.render_scene()

    # preview-only zoom, like the real camera's ScalerCrop (photos stay full frame)
    if self.zoom_level > 1:
      x, y, w, h = self.zoom_crop((0, 0, 640, 480))
      frame = cv2.resize(frame[y:y+h, x:x+w], (640, 480), interpolation=cv2.INTER_LINEAR)

    if self.writer is not None:
      self.writer.write(frame) # before the screen draws REC etc. on it

    return frame

  def render_scene(self):
    t = time.time() - self.started
    frame = self.background.copy()

    # fixed grid so zoom and pan are easy to see
    for gx in range(0, 640, 80):
      cv2.line(frame, (gx, 0), (gx, 480), (200, 200, 200), 1)
    for gy in range(0, 480, 80):
      cv2.line(frame, (0, gy), (640, gy), (200, 200, 200), 1)
    for gx in range(0, 640, 160):
      for gy in range(0, 480, 160):
        cv2.putText(frame, f"{gx // 160},{gy // 160}", (gx + 6, gy + 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (230, 230, 230), 1, cv2.LINE_AA)

    x = int(320 + 220 * np.sin(t * 1.3))
    y = int(240 + 140 * np.sin(t * 2.1))
    cv2.circle(frame, (x, y), 40, (255, 255, 255), -1)
    cv2.putText(frame, "FAKE CAMERA", (230, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2, cv2.LINE_AA)

    if self.bw_enabled:
      grey = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
      # rough stand-in for libcamera's Contrast: stretch around mid-grey
      grey = np.clip((grey.astype(np.float32) - 128) * self.contrast + 128, 0, 255).astype(np.uint8)
      frame = cv2.cvtColor(grey, cv2.COLOR_GRAY2BGR)

    # rough stand-in for auto exposure's EV compensation
    if self.auto_exposure and self.ev_steps:
      frame = cv2.convertScaleAbs(frame, alpha=2 ** self.exposure_value)

    return frame

  def take_picture(self):
    file_base = naming.next_media_base()
    img = cv2.resize(self.render_scene(), self.PHOTO_SIZE)
    cv2.imwrite(file_base + ".jpg", img)
    thumbnails.make_from_array(file_base, img)
    print("fake photo:", file_base + ".jpg")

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
    self.recording_started_at = time.time()
    print("fake recording:", file_base + ".mp4")

  def stop_video_recording(self):
    if self.writer is not None:
      self.writer.release()
      self.writer = None
    self.recording_video = False
    print("fake recording stopped")

  def wait_for_saves(self):
    pass # fake saves are synchronous
