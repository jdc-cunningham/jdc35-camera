# http://github.com/raspberrypi/picamera2/blob/main/examples/mjpeg_server.py

import cv2
import numpy as np
import os
import queue
import time
from camera import naming
from camera.settings import CameraSettings
from gallery import thumbnails
from threading import Lock, Thread
from libcamera import controls
from picamera2 import Picamera2
from picamera2.encoders import H264Encoder
from picamera2.outputs import FfmpegOutput

# shutter speed / ISO / white balance tables, stepping and OSD text are in
# camera/settings.py (shared with FakeCamera); this applies them via picamera2
class Camera(CameraSettings):
  def __init__(self):
    self.picam2 = Picamera2()
    self.recording_video = False
    self.init_settings()
    self.aperture = 0
    self.digital_aperture = False
    self.encoder = None

    # see get_preview_frame()
    self.stalled = False
    self.stall_count = 0
    self.last_preview = None
    self.photo_failed_at = 0 # see take_picture()

    # held while switching camera modes and while grabbing a preview frame,
    # so the display loop never asks for a stream the current mode doesn't have
    self.mode_lock = Lock()

    # photos waiting to be written to disk; each one holds ~37 MB (plus ~25 MB
    # with RAW) in memory, so only 1 can wait while another is being saved
    self.save_queue = queue.Queue(maxsize=1)
    Thread(target=self.save_worker, daemon=True).start()

    # names from settings.WB_MODES -> libcamera values
    # (the modes only narrow AWB's colour temperature range, it still adjusts)
    self.wb_controls = {
      "Auto": controls.AwbModeEnum.Auto,
      "Tung": controls.AwbModeEnum.Tungsten,
      "Indo": controls.AwbModeEnum.Indoor,
      "Fluo": controls.AwbModeEnum.Fluorescent,
      "Dayl": controls.AwbModeEnum.Daylight,
      "Clou": controls.AwbModeEnum.Cloudy
      # Custom
    }

    self.photo_config = self.picam2.create_still_configuration(
      main={"size": self.picam2.sensor_resolution, "format":"RGB888"}
    )

    # same as photo_config plus the sensor's raw stream, used when RAW is on;
    # kept separate because the extra full-res buffer costs a lot of memory
    self.photo_raw_config = self.picam2.create_still_configuration(
      main={"size": self.picam2.sensor_resolution, "format":"RGB888"},
      raw={}
    )

    # full res 4056x3040
    # RGB888 is BGR byte order in memory, which is what OpenCV expects, so the
    # ISP does the colour conversion and frames can be shown with no CPU work
    self.video_config_1x = self.picam2.create_video_configuration(
      main={
        "size": (640, 480),
        "format": "RGB888"
      },
      sensor={
        "output_size": (2028, 1520)
      },
      buffer_count=4
    )

    # main = 1080p for the H.264 encoder (YUV420 is what it takes natively);
    # lores = small 16:9 copy for the on-screen preview while recording
    self.video_recording_config = self.picam2.create_video_configuration(
      main={
        "size": (1920, 1080),
        "format": "YUV420"
      },
      lores={
        "size": (640, 360),
        "format": "YUV420"
      },
      controls={
        "FrameRate": 30
      }
    )

    # full sensor area, e.g. (8, 16, 4056, 3040) on the IMX477 (not 0, 0)
    # ScalerCropMaximum isn't valid until the camera is configured (it gave
    # (8, 16, 64, 64)), so use the sensor's fixed active area instead
    self.full_frame = tuple(self.picam2.camera_properties['PixelArrayActiveAreas'][0])
    self.scaler_crop = self.full_frame

    self.apply_settings()
    # not started here: the camera only runs while a screen shows it (the App
    # starts/stops it on screen changes), which saves ~300 mA on the menus

  # Waits for the next frame, which paces the display loop to the camera frame
  # rate; returns a 640x480 BGR array ready for cv2.imshow.
  #
  # Never waits more than FRAME_TIMEOUT_S: if the camera stops delivering
  # frames (undervoltage, memory pressure, a libcamera hiccup) the main loop
  # would otherwise block forever, and with it the screen and touch input.
  # On a timeout this returns the last good frame and sets self.stalled so
  # the screen can say so; after RESTART_AFTER_STALLS timeouts in a row the
  # camera is restarted. A restart takes ~1 s and has always brought frames
  # back so far, so it's tried on the first timeout.
  FRAME_TIMEOUT_S = 1.0
  RESTART_AFTER_STALLS = 1
  # Testing: while this file exists every frame "times out" for real (tiny
  # timeout), so the stall + restart path can be tried without breaking the
  # camera:  touch /tmp/jdc35-simulate-stall   (rm it to recover)
  SIMULATE_STALL_FILE = "/tmp/jdc35-simulate-stall"

  def get_preview_frame(self):
    timeout = 0.001 if os.path.exists(self.SIMULATE_STALL_FILE) else self.FRAME_TIMEOUT_S

    try:
      frame = self.capture_preview(timeout)
    except TimeoutError:
      return self.on_preview_stall()

    if self.stalled:
      print(f"camera: frames back after {self.stall_count} stalled")
    self.stalled = False
    self.stall_count = 0
    self.last_preview = frame
    # the screen draws its OSD onto what's returned, so hand out a copy and
    # keep last_preview clean for showing during a stall
    return frame.copy()

  def capture_preview(self, timeout):
    with self.mode_lock:
      if not self.recording_video:
        return self.picam2.capture_array("main", wait=timeout)

      # while recording, main is 1080p (too big to show on the Pi 3B), so
      # show the small lores copy instead, letterboxed from 16:9 into 4:3
      frame = self.yuv_to_bgr(self.picam2.capture_array("lores", wait=timeout))

    pad = (480 - frame.shape[0]) // 2
    return cv2.copyMakeBorder(frame, pad, 480 - frame.shape[0] - pad, 0, 0, cv2.BORDER_CONSTANT, value=(0, 0, 0))

  def on_preview_stall(self):
    # the timed-out capture is still queued in picamera2; drop it, or each
    # stall would add another job that fires on some later frame
    self.picam2.cancel_all_and_flush()
    self.stalled = True
    self.stall_count += 1
    print(f"camera: no frame within {self.FRAME_TIMEOUT_S}s (stall #{self.stall_count})")

    # restarting would stop the encoder mid-file, so while recording just keep
    # waiting; the recording either resumes or is stopped with the shutter
    if self.stall_count % self.RESTART_AFTER_STALLS == 0 and not self.recording_video:
      self.restart_streaming()

    if self.last_preview is None:
      return np.zeros((480, 640, 3), dtype=np.uint8)
    return self.last_preview.copy()

  # mode switch + the exposure itself (a few frames' worth with long
  # shutter speeds) + slack for a slow buffer allocation
  def photo_timeout_s(self):
    return 10 + 3 * self.exposure_time / 1_000_000

  def restart_streaming(self):
    print("camera: restarting")
    try:
      with self.mode_lock:
        self.picam2.stop()
        self.picam2.configure(self.video_config_1x)
        self.picam2.start()
      print("camera: restarted")
    except Exception as e:
      # leave it stalled; the next RESTART_AFTER_STALLS timeouts try again
      print("camera: restart failed:", repr(e))

  def get_aperture_display(self):
    if self.aperture == 0:
      return "Manual"

    return self.aperture # electronic

  def manual_controls(self):
    common = {
      # AwbEnable stays on for the named modes too; no custom colour gains yet
      "AwbMode": self.wb_controls[self.wb_mode],
      # 0 = greyscale out of the ISP, so the preview is B&W too
      "Saturation": 0.0 if self.bw_enabled else 1.0,
      # steepens the ISP's tone curve, so preview, video and the B&W .jpg
      # all get it (the .jpg is made from the colour capture, after this)
      "Contrast": float(self.contrast) if self.bw_enabled else 1.0
    }

    # ExposureValue only steers auto exposure; manual uses SS / ISO as set
    if self.auto_exposure:
      return {"AeEnable": True, "ExposureValue": self.exposure_value, **common}

    return {
      "AeEnable": False,
      "ExposureTime": self.exposure_time,
      "AnalogueGain": float(self.analogue_gain),
      **common
    }

  # picamera2 re-applies a config's own "controls" on every configure/mode
  # switch, so the manual settings have to live in every config, not just be
  # set once on the running camera
  def apply_settings(self):
    manual = self.manual_controls()
    full_frame = self.full_frame
    # zoom/pan state lives in settings.py; this turns it into sensor pixels
    self.scaler_crop = self.zoom_crop(full_frame)

    # a fixed ExposureTime/AnalogueGain overrides auto exposure, so drop any
    # leftover manual values from the configs when in auto
    if self.auto_exposure:
      for config in (self.photo_config, self.photo_raw_config, self.video_config_1x, self.video_recording_config):
        config["controls"].pop("ExposureTime", None)
        config["controls"].pop("AnalogueGain", None)

    # zoom is only a focus aid for the live preview; photos always use the
    # full sensor. Video gets no ScalerCrop at all: the 4:3 full frame would
    # be squashed into 16:9, so let libcamera pick the default 16:9 crop
    self.video_config_1x["controls"].update(manual, ScalerCrop=self.scaler_crop)
    # photos are always captured in colour; save_photo() makes the B&W .jpg.
    # Saturation 0 makes the colour matrix in the metadata non-invertible,
    # and the .dng writer inverts it: the save failed with
    # "'l' format requires -2147483648 <= number <= 2147483647"
    photo = {**manual, "Saturation": 1.0}
    self.photo_config["controls"].update(photo, ScalerCrop=full_frame)
    self.photo_raw_config["controls"].update(photo, ScalerCrop=full_frame)
    self.video_recording_config["controls"].update(manual)
    self.video_recording_config["controls"].pop("ScalerCrop", None)

    if self.recording_video:
      self.picam2.set_controls(manual)
    else:
      self.picam2.set_controls({**manual, "ScalerCrop": self.scaler_crop})

  # https://forums.raspberrypi.com/viewtopic.php?t=366084#p2197540
  # https://github.com/raspberrypi/picamera2/blob/main/examples/yuv_to_rgb.py
  def yuv_to_bgr(self, np_arr):
    # picamera2's YUV420 is I420 (Y, then U, then V planes). Not
    # COLOR_YUV420p2BGR: despite the name that's YV12 (V before U), which
    # swapped blue and red in the preview while recording
    return cv2.cvtColor(np_arr, cv2.COLOR_YUV2BGR_I420)

  # called by the shutter button in video mode
  def toggle_video_recording(self):
    if self.recording_video:
      self.stop_video_recording()
    else:
      self.start_video_recording()

  # returns straight away; the hardware encoder and ffmpeg run in the
  # background until stop_video_recording()
  def start_video_recording(self):
    file_base = self.next_media_base()
    video_file_path = file_base + ".mp4"

    # ffmpeg wraps the H.264 stream into .mp4 live (no re-encoding).
    # Fragmented mp4 so a clip cut off by power loss still plays up to the
    # last fragment; a normal mp4 is unplayable without its end index
    output = FfmpegOutput(f"-movflags frag_keyframe+empty_moov {video_file_path}")
    self.encoder = H264Encoder(10000000) # 10 Mbps is plenty for 1080p30

    with self.mode_lock:
      self.picam2.switch_mode(self.video_recording_config)
      self.recording_video = True
      self.recording_started_at = time.time() # for the elapsed time on the OSD
      self.picam2.start_encoder(self.encoder, output, name="main")
      # gallery thumbnail from the small preview stream (16:9, letterboxed
      # by the thumbnail code); much cheaper than decoding the mp4 later
      first_frame = self.yuv_to_bgr(self.picam2.capture_array("lores"))

    thumbnails.make_from_array(file_base, first_frame)
    print("recording:", video_file_path)

  def stop_video_recording(self):
    with self.mode_lock:
      self.picam2.stop_encoder() # also stops ffmpeg, which finishes the file
      self.encoder = None
      self.recording_video = False
      self.picam2.switch_mode(self.video_config_1x)

    print("recording stopped")

  def change_mode(self, mode):
    with self.mode_lock:
      if mode == "full":
        self.picam2.switch_mode(self.photo_config)
      elif mode == "video_recording":
        self.picam2.switch_mode(self.video_recording_config)
      else:
        self.picam2.switch_mode(self.video_config_1x)

  # see camera/naming.py (shared with FakeCamera)
  def next_media_base(self):
    return naming.next_media_base()

  # the shutter delay (shutter_delay_s) is counted down by PreviewScreen so the
  # preview keeps running; this always captures immediately
  def take_picture(self):
    file_base = self.next_media_base()
    # debug: compare requested settings against what the camera actually used
    try:
      self.log_metadata("preview", self.picam2.capture_metadata(wait=self.FRAME_TIMEOUT_S))
    except TimeoutError:
      self.picam2.cancel_all_and_flush()

    # capture only; copy the data out and release the camera buffers right
    # away so the preview can carry on while the files are written
    config = self.photo_raw_config if self.raw_enabled else self.photo_config
    try:
      with self.mode_lock:
        request = self.picam2.switch_mode_and_capture_request(config, wait=self.photo_timeout_s())
    except Exception as e:
      # e.g. OSError ENOMEM: the full-res buffers (~37 MB, +25 MB with RAW)
      # couldn't be allocated because RAM is short. Without this the app
      # crashed; now the photo is lost but the camera comes back
      print("photo capture failed:", repr(e))
      self.picam2.cancel_all_and_flush()
      self.photo_failed_at = time.time()
      self.restart_streaming() # the mode switch may have left it stopped
      return
    job = {
      "file_base": file_base,
      "array": request.make_array("main"),
      "bw": self.bw_enabled,
      "raw": None
    }
    metadata = request.get_metadata()
    self.log_metadata("photo", metadata)

    if self.raw_enabled:
      job["raw"] = {
        "buffer": request.make_buffer("raw"),
        "metadata": metadata,
        "config": request.config["raw"]
      }

    request.release()

    # blocks only if a previous photo is still waiting to be saved
    self.save_queue.put(job)

  # runs in the background thread so the shutter button frees up as soon as
  # the frame is captured
  def save_worker(self):
    while True:
      job = self.save_queue.get()
      try:
        self.save_photo(job)
      except Exception as e:
        print("photo save failed:", job["file_base"], e)
      finally:
        self.save_queue.task_done()

  def save_photo(self, job):
    array = job["array"]

    if job["bw"]:
      # captured in colour (see apply_settings); 1 channel also makes the file smaller
      array = cv2.cvtColor(array, cv2.COLOR_BGR2GRAY)

    # .jpg first, so a failed .dng never costs the photo itself
    cv2.imwrite(job["file_base"] + ".jpg", array)
    thumbnails.make_from_array(job["file_base"], array) # from memory, no re-read

    if job["raw"]:
      # raw sensor data is always colour; B&W only affects the .jpg
      raw = job["raw"]
      try:
        self.picam2.helpers.save_dng(raw["buffer"], raw["metadata"], raw["config"], job["file_base"] + ".dng")
      except Exception as e:
        print("raw save failed:", job["file_base"], repr(e))

  # call before exiting so photos still being saved aren't lost
  def wait_for_saves(self):
    self.save_queue.join()

  def log_metadata(self, label, md):
    print(
      f"[{label}] set: ae={'auto' if self.auto_exposure else 'manual'} exp={self.exposure_time} gain={self.analogue_gain} wb={self.wb_mode} zoom={self.zoom_level}x raw={self.raw_enabled} bw={self.bw_enabled} | "
      f"actual: exp={md.get('ExposureTime')} gain={md.get('AnalogueGain')} "
      f"temp={md.get('ColourTemperature')} crop={md.get('ScalerCrop')}"
    )

  # Called by the App when a screen that shows the camera opens / closes.
  # Starting takes ~1 s; the configs carry the current settings and zoom, so
  # they're back as they were.
  @property
  def streaming(self):
    return self.picam2.started

  def start_streaming(self):
    if self.picam2.started:
      return
    try:
      with self.mode_lock:
        self.picam2.configure(self.video_config_1x)
        self.picam2.start()
      print("camera: started")
    except Exception as e:
      # left stopped: get_preview_frame() times out and restart_streaming()
      # tries again, with "camera not responding" on screen meanwhile
      print("camera: start failed:", repr(e))

  def stop_streaming(self):
    # recording only happens on the camera screen, but never cut a file short
    if not self.picam2.started or self.recording_video:
      return
    with self.mode_lock:
      self.picam2.stop()
    self.stalled = False
    self.stall_count = 0
    self.last_preview = None # don't show a stale frame on the next stall
    print("camera: stopped")
