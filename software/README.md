# About

Menu system for JDC35.

This is vibe-coded, it started out manually written following my other cameras and the Pelicam camera software I started but didn't finish. The iteration of features is just so fast... I can test and experiment then dial it down to something more polished as I use it in the wild.

All vibe-coded contributions have claude code in the commit messages.

# Features

- photography
  - regular, black & white, RAW
  - zoom (1x, 3x, 5x) and panning for focus checking
  - shutter delay for windy days on tripod
- video
  - basic 1080p
- gallery to view photos and video thumbnail
  - ability to delete each photo
  - can pan zoom inside the individual photo view
- battery profiling
  - using CRON max uptime (let camera run till it dies)
  - manual reset after charging

# Dependencies and setup

Refer to this [guide](https://github.com/jdc-cunningham/basic-python-rpi-touch-menu) for how I do my GUI menus right now given a Raspberry Pi with DSI touch screen interface.

TL;DR

Run the following:

- `$sudo chmod +x install-deps.sh`
- `$sudo chmod +x openbox`
- `$sudo chmod +x main.py`
- `$.install-deps.sh`
- `$sudo xinit ./openbox` (for dev)

## Start on boot (systemd)

`jdc35-camera.service` runs the same `xinit ./openbox` at boot as root and restarts it if the app exits or crashes.

- `$sudo cp jdc35-camera.service /etc/systemd/system/`
- `$sudo systemctl daemon-reload`
- `$sudo systemctl enable --now jdc35-camera`

Then:

- `$sudo systemctl stop jdc35-camera` before running `sudo xinit ./openbox` by hand
- `$sudo systemctl restart jdc35-camera` after pulling new code
- `$journalctl -u jdc35-camera -f` to see the app's output and errors

## Battery estimate (cron)

The `batt: 4hrs` estimate counts uptime minutes with cron. Add these to root's crontab (`$sudo crontab -e`), root because the service runs as root and owns the database:

```
@reboot cd /home/pi/jdc35-camera/software && /usr/bin/python3 -m battery.uptime boot
* * * * * cd /home/pi/jdc35-camera/software && /usr/bin/python3 -m battery.uptime tick
```

- `@reboot`: saves the battery life if a battery profile run just ended
- `* * * * *`: every minute, adds 1 to uptime

Uptime is minutes of use since the last charge, so it carries on across reboots. It goes back to 0 when you answer "yes" to "Is the battery fully charged?", which shows after the boot splash once ~70% of the battery life is used, or via settings → battery charged.

Check it with `$sudo crontab -l`. After a few minutes `$sqlite3 camera/jdc35.db "select * from kv"` should show `uptime_minutes` going up.

# Developing without the physical camera

The menus can be run on a regular computer with a fake camera (moving test image, no picamera2 or GPIO). Every rendered screen is also saved as a PNG so menu changes can be checked without the camera being on.

Install OpenCV, then run from this `software` folder:

- `$pip install opencv-python numpy`
- `$python dev.py` opens an interactive 640x480 window
  - click = touch/tap, Enter (or space) = shutter button, `p` = save a snapshot, `q` = quit
- `$python dev.py --headless "wait:6, snap, shutter, wait:1, snap"` runs without a window, steps through the script then quits
  - steps: `wait:<seconds>`, `shutter`, `tap:<x>:<y>`, `snap`
- `$python dev.py --battery-profile` starts in the battery profile screen

Output goes to `dev_output/` (gitignored):

- `dev_output/screens/latest.png` is whatever is on screen now (refreshed ~4x/s), keep it open in an image viewer
- `dev_output/screens/0001_BootScreen.png` etc. one PNG per screen change plus snapshots, cleared on each run
- `dev_output/data/` fake photos/videos, thumbnails and a separate database, so real media is never touched

When a new screen calls something new on the camera (zoom, ISO, etc.), add a matching method to `camera/fake_camera.py`.

# Better code

Right now there is visible screen tearing due to using opencv and X11 to display frames vs. displaying directly through picamera2.

Will also need to switch to evdev since OpenCV won't provide the touch coordinate

# AI usage

Initially I wrote the code by hand but later I used Claude Code to improve the code as the Pi 3B's slower performance made the bad code noticeable in terms of performance. Further I wanted to get this camera to a usable state quickly and I don't have a lot of time.

I'm still doing things actively myself like the menu design but I've written a lot of this code already before in other repos.

Nope we're full sending it lol, I want to get a functional camera as fast as possible then polish it
