import cv2
import numpy as np

class Menu:
  def __init__(self, window_name, state, touch_interface):
    self.font = cv2.FONT_HERSHEY_SIMPLEX
    self.state = state
    self.window_name = window_name
    self.touch_interface = touch_interface

  def setup_window(self):
    window_width = 640
    window_height = 480
    cv2.namedWindow(self.window_name, cv2.WINDOW_NORMAL)
    cv2.setWindowProperty(self.window_name, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN) # hide GUI window border and menu buttons
    cv2.setMouseCallback(self.window_name, self.touch_interface.handle_touch)

  # this could actually read from the output of /etc/os-release, inxi, uname, etc...
  # this is larping for now
  def gen_splash_screen(self):
    img = np.zeros((480, 640, 4), dtype=np.uint8)
    
    # apply boot chan overlay
    boot_chan = cv2.imread("/home/pi/jdc35-camera/software/images/boot-chan-no-bg.png", -1)
    x_offset = 300
    y_offset = 150
    y1, y2 = y_offset, y_offset + boot_chan.shape[0]
    x1, x2 = x_offset, x_offset + boot_chan.shape[1]
    alpha_s = boot_chan[:, :, 3] / 255.0 # deal with transparency
    alpha_l = 1.0 - alpha_s

    for c in range(0, 3):
      img[y1:y2, x1:x2, c] = (alpha_s * boot_chan[:, :, c] +
                                alpha_l * img[y1:y2, x1:x2, c])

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
    else:
      img = np.zeros((480, 640, 4), dtype=np.uint8)

    return img
