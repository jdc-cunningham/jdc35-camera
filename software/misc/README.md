# Wifi Checker

This script is so that the Pi is hopefully always connected to your WiFi network since the files are modified through WiFi.

The main reason this needs to exist is none of the ports are exposed on the RPi on this camera.

So if you can't get WiFi to come up at all no matter how many times you restart, you will have to take the entire camera apart.

In order to plug in a USB keyboard that part sucks.

# AI instructions on systemd

Make `wifi-checker.py` file executable

`$sudo chmod +x /usr/local/bin/wifi_watchdog.py`
`$sudo nano /etc/systemd/system/wifi-watchdog.service`

Paste - verify the path is right to the file

```
[Unit]
Description=Wi-Fi Auto-Connect Watchdog
After=network.target

[Service]
Type=simple
ExecStart=/usr/bin/python3 /home/pi/jdc35-camera/software/misc/wifi-checker.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

# Enable

`$sudo systemctl daemon-reload`
`$sudo systemctl enable wifi-watchdog.service`
`$sudo systemctl start wifi-watchdog.service`
