import cv2
import numpy as np
import time

SCREEN_SIZE = (480, 640, 3) # height, width, BGR channels (same as camera frames)

class Menu:
  def __init__(self, window_name, state, screen, camera):
    self.font = cv2.FONT_HERSHEY_SIMPLEX
    self.state = state
    self.window_name = window_name
    self.screen = screen
    self.boot_chan_path = "/home/pi/jdc35-camera/software/images/boot-chan-no-bg.png"
    self.camera = camera

    # TODO: animate boot-chan (rotate / scale up and down)
    # - use cv2.getRotationMatrix2D(center, angle, scale) + cv2.warpAffine on
    #   the RGBA image, not pure numpy (much slower on the Pi 3B)
    # - pre-render the whole loop once at startup (e.g. 60 frames, blended
    #   onto the background) and just cycle through them in get_menu_scene,
    #   so each frame only costs the imshow
    # - size the canvas for the largest angle/scale so corners don't clip
    # - lower the menu waitKey (currently 50 ms) to ~33 ms while animating
    #   for smoother motion

    # load the overlay once and pre-split it into colour and alpha
    overlay_img = cv2.imread(self.boot_chan_path, cv2.IMREAD_UNCHANGED)
    self.overlay_bgr = overlay_img[:, :, :3].astype(np.float32)
    self.overlay_alpha = overlay_img[:, :, 3:4].astype(np.float32) / 255.0

    # static scenes are rendered once and reused every frame
    self.splash_scene = self.gen_splash_screen()
    self.home_scene = self.gen_home_scene()

  def setup_window(self):
    window_width = 640
    window_height = 480
    cv2.namedWindow(self.window_name, cv2.WINDOW_NORMAL)
    cv2.setWindowProperty(self.window_name, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN) # hide GUI window border and menu buttons
    cv2.setMouseCallback(self.window_name, self.screen.handle_touch)

  def apply_overlay(self, base_img, x_offset, y_offset):
    h, w = self.overlay_alpha.shape[:2]
    y1, y2 = y_offset, y_offset + h
    x1, x2 = x_offset, x_offset + w
    roi = base_img[y1:y2, x1:x2].astype(np.float32)
    # deal with transparency, all channels at once
    base_img[y1:y2, x1:x2] = (self.overlay_alpha * self.overlay_bgr +
                              (1.0 - self.overlay_alpha) * roi).astype(np.uint8)
    return base_img

  # this could actually read from the output of /etc/os-release, inxi, uname, etc...
  # this is larping for now
  def gen_splash_screen(self):
    img = np.zeros(SCREEN_SIZE, dtype=np.uint8)

    x_offset = 300
    y_offset = 150
    img = self.apply_overlay(img, x_offset, y_offset)

    cv2.putText(img, 'camera name:', (20, 30), self.font, 0.8, (0, 255, 255), 2, cv2.LINE_AA)
    cv2.putText(img, 'JDC35', (190, 30), self.font, 0.8, (255, 255, 255), 2, cv2.LINE_AA)
    cv2.putText(img, 'system:', (20, 60), self.font, 0.8, (0, 255, 255), 2, cv2.LINE_AA)
    cv2.putText(img, 'Raspberry Pi 3B', (118, 60), self.font, 0.8, (255, 255, 255), 2, cv2.LINE_AA)
    cv2.putText(img, 'os:', (20, 90), self.font, 0.8, (0, 255, 255), 2, cv2.LINE_AA)
    cv2.putText(img, 'Raspberry Pi OS Lite 64-bit', (59, 90), self.font, 0.8, (255, 255, 255), 2, cv2.LINE_AA)
    cv2.putText(img, 'linux kernel:', (20, 120), self.font, 0.8, (0, 255, 255), 2, cv2.LINE_AA)
    cv2.putText(img, '6.18.65+rpt-rpi-v8', (168, 120), self.font, 0.8, (255, 255, 255), 2, cv2.LINE_AA)
    cv2.putText(img, 'hardware:', (20, 150), self.font, 0.8, (0, 255, 255), 2, cv2.LINE_AA)
    cv2.putText(img, 'cortex-a53 ARMv8', (144, 150), self.font, 0.8, (255, 255, 255), 2, cv2.LINE_AA)
    cv2.putText(img, 'quad-core 1GB RAM', (144, 180), self.font, 0.8, (255, 255, 255), 2, cv2.LINE_AA)

    return img

  def get_menu_scene(self):
    if self.state.booting:
      return self.splash_scene

    if self.state.camera_active:
      # keep the preview up for as long as a recording is running
      if not self.camera.recording_video and int(time.time()) - self.state.shutter_pressed_time >= 10:
        self.state.camera_active = False
      else:
        return self.camera.get_preview_frame()

    return self.home_scene

  def gen_home_scene(self):
    img = np.zeros(SCREEN_SIZE, dtype=np.uint8)
    cv2.putText(img, 'Home Menu', (20, 40), self.font, 1.5, (0, 255, 255), 2, cv2.LINE_AA)
    x_offset = 300
    y_offset = 150
    img = self.apply_overlay(img, x_offset, y_offset)
    return img
