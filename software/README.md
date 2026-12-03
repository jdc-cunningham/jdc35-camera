# About

Menu system for JDC35

# Dependencies and setup

Refer to this [guide](https://github.com/jdc-cunningham/basic-python-rpi-touch-menu) for how I do my GUI menus right now given a Raspberry Pi with DSI touch screen interface.

TL;DR

Run the following:

- `$sudo chmod +x install-deps.sh`
- `$sudo chmod +x openbox`
- `$sudo chmod +x main.py`
- `$.install-deps.sh`
- `$sudo xinit ./openbox` (for dev)

Later the openbox above will be called by systemd

# Better code

Right now there is visible screen tearing due to using opencv and X11 to display frames vs. displaying directly through picamera2.

Will also need to switch to evdev since OpenCV won't provide the touch coordinate
