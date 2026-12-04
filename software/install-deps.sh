#!/bin/bash

# OS update
sudo apt update
sudo apt install python3-picamera2
sudo apt install -y ffmpeg # wraps recorded H.264 into .mp4 (picamera2 FfmpegOutput)
sudo apt install -y sqlite3 # CLI only, for inspecting camera/jdc35.db by hand; python's sqlite3 module is built in
sudo apt upgrade

# set and activate venv
python3 -m venv --system-site-packages .jdc35-camera
source .jdc35-camera/bin/activate
python -m pip install -r requirements.txt

# deps for GUI
sudo apt install -y \
  build-essential \
  libcap-dev \
  openbox \
  obconf \
  xinit \
  x11-xserver-utils \
  xterm \
  menu \
  xorg \
  unclutter \
  xinput