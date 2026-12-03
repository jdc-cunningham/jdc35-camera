# http://github.com/raspberrypi/picamera2/blob/main/examples/mjpeg_server.py

import cv2
import queue
from camera import naming
from gallery import thumbnails
from threading import Lock, Thread
from libcamera import controls
from picamera2 import Picamera2
from picamera2.encoders import H264Encoder
from picamera2.outputs import FfmpegOutput

class Camera:
  def __init__(self):
    self.picam2 = Picamera2()
    self.zoom_level = 1
    self.pan_offset_x = 0
    self.pan_offset_y = 0
    self.shutter_delay_on = False
    self.analogue_gain = 1
    self.exposure_time = 16666 # micro seconds
    self.auto_exposure = True # camera picks shutter/gain until one is changed
    self.aperture = 0
    self.digital_aperture = False
    self.wb_mode = "Auto"
    self.raw_enabled = False # also save a .dng (sensor data) next to the .jpg
    self.bw_enabled = False # black and white preview, photos and video
    self.video_mode = False # shutter button starts/stops recording instead of taking photos
    self.recording_video = False
    self.encoder = None

    # held while switching camera modes and while grabbing a preview frame,
    # so the display loop never asks for a stream the current mode doesn't have
    self.mode_lock = Lock()

    # photos waiting to be written to disk; each one holds ~37 MB (plus ~25 MB
    # with RAW) in memory, so only 1 can wait while another is being saved
    self.save_queue = queue.Queue(maxsize=1)
    Thread(target=self.save_worker, daemon=True).start()

    self.shutter_speed_map = {
      125: "1/8000",
      250: "1/4000",
      500: "1/2000",
      1000: "1/1000",
      2000: "1/500",
      4000: "1/250",
      8000: "1/125",
      16666: "1/60",
      33333: "1/30",
      66666: "1/15",
      125000: "1/8",
      250000: "1/4",
      500000: "1/2",
      1000000: "1",
      2000000: "2",
      4000000: "4",
      8000000: "8",
      15000000: "15",
      30000000: "30"
    }

    self.iso_map = {
      1: 100,
      2: 200,
      4: 400,
      8: 800,
      16: 1600,
      22: 2200 # about the IMX477's max analogue gain (~22.26)
    }

    self.wb_modes = {
      # ordered warm light -> cool light so UP/DOWN steps predictably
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

    self.setup_iso()
    self.apply_settings()
    self.start_streaming()

  # blocks until the next frame arrives, which paces the display loop to the
  # camera frame rate; returns a 640x480 BGR array ready for cv2.imshow
  def get_preview_frame(self):
    with self.mode_lock:
      if not self.recording_video:
        return self.picam2.capture_array("main")

      # while recording, main is 1080p (too big to show on the Pi 3B), so
      # show the small lores copy instead, letterboxed from 16:9 into 4:3
      frame = self.yuv_to_bgr(self.picam2.capture_array("lores"))

    pad = (480 - frame.shape[0]) // 2
    return cv2.copyMakeBorder(frame, pad, 480 - frame.shape[0] - pad, 0, 0, cv2.BORDER_CONSTANT, value=(0, 0, 0))

  def update_white_balance(self, button):
    key_map = list(self.wb_modes)
    wb_pos = key_map.index(self.wb_mode)

    if button == "UP":
      if wb_pos < len(key_map) - 1:
        wb_pos += 1

    if button == "DOWN":
      if wb_pos > 0:
        wb_pos -= 1

    self.wb_mode = key_map[wb_pos]

    # have to leave AwbEnable on if using specific settings or auto
    # not using custom colour gains yet
    self.apply_settings()

  # this is not real
  def get_iso_display(self, analogue_gain):
    return self.iso_map[analogue_gain]
  
  def update_iso(self, button):
    key_map = list(self.iso_map)
    gain_pos = key_map.index(self.analogue_gain)

    if button == "UP":
      if gain_pos < len(key_map) - 1:
        gain_pos += 1

    if button == "DOWN":
      if gain_pos > 0:
        gain_pos -= 1

    self.analogue_gain = key_map[gain_pos]
    self.auto_exposure = False
    self.apply_settings()

  # this is JavaScript code but how to get these values
  # eval is dangerous if you're not controlling the input
  # const getMicroseconds = (fractionalSecond) => {
  #   const float = eval(fractionalSecond);
  #   console.log(float * 1000000);
  # };
  # getMicroseconds("1/8000");
  def get_shutter_speed_display(self, exposure_time):
    return self.shutter_speed_map[exposure_time]
  
  def update_shutter_speed(self, button):
    key_map = list(self.shutter_speed_map)
    iso_pos = key_map.index(self.exposure_time)

    if button == "UP":
      if iso_pos < len(key_map) - 1:
        iso_pos += 1

    if button == "DOWN":
      if iso_pos > 0:
        iso_pos -= 1

    self.exposure_time = key_map[iso_pos]
    self.auto_exposure = False
    self.apply_settings()

  def get_aperture_display(self):
    if self.aperture == 0:
      return "Manual"

    return self.aperture # electronic

  def manual_controls(self):
    common = {
      "AwbMode": self.wb_modes[self.wb_mode],
      # 0 = greyscale out of the ISP, so the preview is B&W too
      "Saturation": 0.0 if self.bw_enabled else 1.0
    }

    if self.auto_exposure:
      return {"AeEnable": True, **common}

    return {
      "AeEnable": False,
      "ExposureTime": self.exposure_time,
      "AnalogueGain": float(self.analogue_gain),
      **common
    }

  def toggle_raw(self):
    self.raw_enabled = not self.raw_enabled

  def toggle_bw(self):
    self.bw_enabled = not self.bw_enabled
    self.apply_settings()

  def set_auto_exposure(self, on):
    self.auto_exposure = on
    self.apply_settings()

  # picamera2 re-applies a config's own "controls" on every configure/mode
  # switch, so the manual settings have to live in every config, not just be
  # set once on the running camera
  def apply_settings(self):
    manual = self.manual_controls()
    full_frame = self.full_frame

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
    self.photo_config["controls"].update(manual, ScalerCrop=full_frame)
    self.photo_raw_config["controls"].update(manual, ScalerCrop=full_frame)
    self.video_recording_config["controls"].update(manual)
    self.video_recording_config["controls"].pop("ScalerCrop", None)

    if self.recording_video:
      self.picam2.set_controls(manual)
    else:
      self.picam2.set_controls({**manual, "ScalerCrop": self.scaler_crop})

  # ISO isn't really a thing picamera2 it's referred to as gain
  def setup_iso(self):
    min_ag, max_ag, _ = self.picam2.camera_controls['AnalogueGain']
    self.analogue_gain = int(min_ag)

  def update_pan(self, direction):
    if self.recording_video: # zoom/pan is preview-only, not while recording
      return

    width = 0
    height = 0
    max_pan = 4 if self.zoom_level == 5 else 2

    if self.zoom_level == 3:
      width = 1352
      height = 1014

    if self.zoom_level == 5:
      width = 811
      height = 608

    if direction == "LEFT":
      if self.pan_offset_x > 0:
        self.pan_offset_x -= 1

    if direction == "RIGHT":
      if self.pan_offset_x < max_pan:
        self.pan_offset_x += 1

    if direction == "UP":
      if self.pan_offset_y > 0:
        self.pan_offset_y -= 1

    if direction == "DOWN":
      if self.pan_offset_y < max_pan:
        self.pan_offset_y += 1

    self.scaler_crop = (self.pan_offset_x * width, self.pan_offset_y * height, width, height)
    self.apply_settings()

  def zoom_in(self):
    if self.recording_video:
      return

    if self.zoom_level == 1:
      self.zoom_level = 3
      self.pan_offset_x = 1
      self.pan_offset_y = 1
      self.scaler_crop = (1352, 1013, 1352, 1014)
    else:
      self.zoom_level = 5
      self.pan_offset_x = 2
      self.pan_offset_y = 2
      # need to set offset based on current position vs. going to center
      self.scaler_crop = (1353, 1013, 811, 608)

    self.apply_settings()

  def zoom_out(self):
    if self.recording_video:
      return

    if self.zoom_level == 5:
      self.zoom_level = 3
      self.pan_offset_x = 1
      self.pan_offset_y = 1
      self.scaler_crop = (1352, 1013, 1352, 1014)
    else:
      self.zoom_level = 1
      self.pan_offset_x = 0
      self.pan_offset_y = 0
      self.scaler_crop = self.full_frame

    self.apply_settings()

  # https://forums.raspberrypi.com/viewtopic.php?t=366084#p2197540
  # https://github.com/raspberrypi/picamera2/blob/main/examples/yuv_to_rgb.py
  def yuv_to_bgr(self, np_arr):
    return cv2.cvtColor(np_arr, cv2.COLOR_YUV420p2BGR)

  # for the future touch menu: switch the shutter button between photo/video
  def toggle_video_mode(self):
    if not self.recording_video:
      self.video_mode = not self.video_mode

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

  # the shutter delay (self-timer) is counted down by PreviewScreen so the
  # preview keeps running; this always captures immediately
  def take_picture(self):
    file_base = self.next_media_base()
    # debug: compare requested settings against what the camera actually used
    self.log_metadata("preview", self.picam2.capture_metadata())

    # capture only; copy the data out and release the camera buffers right
    # away so the preview can carry on while the files are written
    config = self.photo_raw_config if self.raw_enabled else self.photo_config
    with self.mode_lock:
      request = self.picam2.switch_mode_and_capture_request(config)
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
    if job["raw"]:
      # raw sensor data is always colour; B&W only affects the .jpg
      raw = job["raw"]
      self.picam2.helpers.save_dng(raw["buffer"], raw["metadata"], raw["config"], job["file_base"] + ".dng")

    array = job["array"]

    if job["bw"]:
      # ISP output is already grey; storing 1 channel makes the file smaller
      array = cv2.cvtColor(array, cv2.COLOR_BGR2GRAY)

    cv2.imwrite(job["file_base"] + ".jpg", array)
    thumbnails.make_from_array(job["file_base"], array) # from memory, no re-read

  # call before exiting so photos still being saved aren't lost
  def wait_for_saves(self):
    self.save_queue.join()

  def log_metadata(self, label, md):
    print(
      f"[{label}] set: ae={'auto' if self.auto_exposure else 'manual'} exp={self.exposure_time} gain={self.analogue_gain} wb={self.wb_mode} zoom={self.zoom_level}x raw={self.raw_enabled} bw={self.bw_enabled} | "
      f"actual: exp={md.get('ExposureTime')} gain={md.get('AnalogueGain')} "
      f"temp={md.get('ColourTemperature')} crop={md.get('ScalerCrop')}"
    )

  def start_streaming(self):
    self.picam2.configure(self.video_config_1x)
    self.picam2.start()
