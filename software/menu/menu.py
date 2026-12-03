import cv2
import numpy as np
import time

class Menu:
  def __init__(self, window_name, state, screen, camera):
    self.font = cv2.FONT_HERSHEY_SIMPLEX
    self.state = state
    self.window_name = window_name
    self.screen = screen
    self.boot_chan_path = "/home/pi/jdc35-camera/software/images/boot-chan-no-bg.png"
    self.camera = camera

  def setup_window(self):
    window_width = 640
    window_height = 480
    cv2.namedWindow(self.window_name, cv2.WINDOW_NORMAL)
    cv2.setWindowProperty(self.window_name, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN) # hide GUI window border and menu buttons
    cv2.setMouseCallback(self.window_name, self.screen.handle_touch)

  def apply_overlay(self, base_img, small_img_path, x_offset, y_offset):
    overlay_img = cv2.imread(small_img_path, -1)
    y1, y2 = y_offset, y_offset + overlay_img.shape[0]
    x1, x2 = x_offset, x_offset + overlay_img.shape[1]
    alpha_s = overlay_img[:, :, 3] / 255.0 # deal with transparency
    alpha_l = 1.0 - alpha_s

    for c in range(0, 3):
      base_img[y1:y2, x1:x2, c] = (alpha_s * overlay_img[:, :, c] +
                                alpha_l * base_img[y1:y2, x1:x2, c])
    
    return base_img

  # this could actually read from the output of /etc/os-release, inxi, uname, etc...
  # this is larping for now
  def gen_splash_screen(self):
    img = np.zeros((480, 640, 4), dtype=np.uint8)

    x_offset = 300
    y_offset = 150
    img = self.apply_overlay(img, self.boot_chan_path, x_offset, y_offset)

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
      img = self.gen_splash_screen()
    elif self.state.camera_active:
      time_now = int(time.time())

      if time_now - self.state.shutter_pressed_time >= 10:
        self.state.camera_active = False
        img = self.gen_home_scene()
      else:
        img = self.camera.buf_to_pil_img(self.camera.output.frame)
    else:
      img = self.gen_home_scene()

    return img

  def gen_home_scene(self):
    img = np.zeros((480, 640, 4), dtype=np.uint8)
    cv2.putText(img, 'Home Menu', (20, 40), self.font, 1.5, (0, 255, 255), 2, cv2.LINE_AA)
    x_offset = 300
    y_offset = 150
    img = self.apply_overlay(img, self.boot_chan_path, x_offset, y_offset)
    return img
