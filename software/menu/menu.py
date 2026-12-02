import cv2
import numpy as np

font = cv2.FONT_HERSHEY_SIMPLEX

# this could actually read from the output of /etc/os-release, inxi, uname, etc...
# this is larping for now
def gen_splash_screen():
  img = np.zeros((480, 640, 3), dtype=np.uint8)
  cv2.putText(img, 'camera name:', (20, 25), font, 0.8, (0, 255, 255), 2, cv2.LINE_AA)
  cv2.putText(img, 'JDC35', (20, 25), font, 0.8, (255, 255, 255), 2, cv2.LINE_AA)
  # cv2.putText(img, 'system:', (20, 50), font, 0.8, (255, 255, 0), 2, cv2.LINE_AA)
  # cv2.putText(img, 'Raspberry Pi 3B', (120, 50), font, 0.8, (255, 255, 255), 2, cv2.LINE_AA)
  # cv2.putText(img, 'os:', (20, 25), font, 0.8, (255, 255, 0), 2, cv2.LINE_AA)
  # cv2.putText(img, 'Raspberry Pi OS Lite 64-bit', (50, 25), font, 0.8, (255, 255, 255), 2, cv2.LINE_AA)
  # cv2.putText(img, 'linux kernel:', (20, 5), font, 0.8, (255, 255, 0), 2, cv2.LINE_AA)
  # cv2.putText(img, '6.18.65+rpt-rpi-v8', (20, 50), font, 0.8, (255, 255, 255), 2, cv2.LINE_AA)
  # cv2.putText(img, 'hardware:', (20, 75), font, 0.8, (255, 255, 0), 2, cv2.LINE_AA)
  # cv2.putText(img, 'hardware: cortex-a53 ARMv8', (20, 75), font, 0.8, (255, 255, 255), 2, cv2.LINE_AA)
  # cv2.putText(img, 'quad-core 1GB RAM', (142, 75), font, 0.8, (255, 255, 255), 2, cv2.LINE_AA)
  return img
