import cv2

# Only turns touches into events; what a tap does is up to the current
# screen (see ui/screens.py)
#
# TODO: gestures / pinch zoom
# - Single touch only: X turns touches into one emulated mouse pointer and
#   OpenCV's mouse callback only sees that, even if the panel is multitouch
#   (check with `sudo evtest`: ABS_MT_SLOT 0 and 1 = multitouch)
# - Drag / scroll / swipe / long press work with what's here: queue down /
#   move (EVENT_MOUSEMOVE + EVENT_FLAG_LBUTTON) / up events and derive
#   gestures from them. Merge the moves queued in one frame into one.
#   One-finger rotation = a dial: math.atan2(y - cy, x - cx) per move
# - Pinch zoom needs real multitouch: read /dev/input/eventX with python-evdev
#   in a thread alongside X (libinput doesn't grab the device). Then:
#   - use evdev for ALL touch and drop the OpenCV mouse callback, or every
#     touch arrives twice
#   - raw panel coordinates aren't rotated by the xinput matrix in the
#     openbox script, so rotate them here
#   - user must be in the `input` group
#   - zoom has fixed steps (1x/3x/5x), so finger distance ratio > ~1.5 =
#     zoom in a step, < ~0.67 = zoom out a step
#   This also carries over unchanged if X is dropped for the DRM preview
# - Single-finger alternatives: double-tap to cycle zoom, a zoom slider/dial,
#   drag to pan while zoomed (maps to camera.update_pan)
class Touch:
  def __init__(self, events):
    self.events = events

  # registered with cv2.setMouseCallback in App.setup_window
  def handle_touch(self, event, x, y, flags, param):
    if event == cv2.EVENT_LBUTTONDOWN:
      self.events.put(("tap", x, y))
      print(x, y)
