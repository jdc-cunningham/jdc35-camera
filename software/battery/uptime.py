# Battery life estimate without an ADC or current shunt: count minutes of
# use since the last charge, and measure how many minutes a full battery
# lasts with a profile run (see BatteryProfileScreen in ui/screens.py).
#
# Run by cron from the software/ folder (as the same user as the app, e.g.
# `sudo crontab -e` if the app runs under sudo):
#
#   @reboot cd /home/pi/jdc35-camera/software && /usr/bin/python3 -m battery.uptime boot
#   * * * * * cd /home/pi/jdc35-camera/software && /usr/bin/python3 -m battery.uptime tick

import sys
from database import db

# every minute
def tick():
  db.increment(db.UPTIME_MINUTES)

# Uptime is minutes of use since the battery was last charged, so it carries
# on across reboots (rebooting on a half-empty battery doesn't make it full).
# It's reset by mark_charged(): the "battery charged?" prompt after the boot
# splash, or settings -> battery charged.

# once at boot. If the last run was a battery profile, the camera ran until
# the battery died, so the uptime it reached is the battery life. The battery
# was dead then, so it's assumed charged before this boot.
def boot():
  if db.get_int(db.BATTERY_PROFILING) == 1:
    last_uptime = db.get_int(db.UPTIME_MINUTES)
    db.set_value(db.MAX_UPTIME_MINUTES, last_uptime)
    db.set_value(db.BATTERY_PROFILING, 0)
    db.set_value(db.UPTIME_MINUTES, 0)
    print(f"battery profile finished: {last_uptime} min")

def mark_charged():
  db.set_value(db.UPTIME_MINUTES, 0)

# after the boot splash, ask "battery charged?" once this much of the
# measured battery life has been used, as a reminder to charge
CHARGE_PROMPT_AT = 0.7

def should_ask_charged():
  max_uptime = db.get_int(db.MAX_UPTIME_MINUTES)
  if max_uptime == 0 or db.get_int(db.BATTERY_PROFILING) == 1:
    return False # no profile yet, or one whose result cron hasn't saved yet
  return db.get_int(db.UPTIME_MINUTES) >= CHARGE_PROMPT_AT * max_uptime

# rough remaining minutes, or None until a profile has been run;
# assumes the camera was booted on a full battery
def remaining_minutes():
  max_uptime = db.get_int(db.MAX_UPTIME_MINUTES)
  if max_uptime == 0:
    return None

  return max(0, max_uptime - db.get_int(db.UPTIME_MINUTES))

# OSD text, e.g. "batt: 4hrs", "batt: 2.5hrs", "batt: 45min", "batt: ?"
def remaining_display():
  minutes = remaining_minutes()

  if minutes is None:
    return "batt: ?" # no profile run yet

  if minutes >= 600:
    return f"batt: {round(minutes / 60)}hrs"

  if minutes >= 60:
    return f"batt: {minutes / 60:.1f}hrs".replace(".0hrs", "hrs")

  return f"batt: {minutes}min"

# rough remaining battery from uptime, or None until a profile has been run;
# assumes the camera was booted on a full battery
def remaining_percent():
  max_uptime = db.get_int(db.MAX_UPTIME_MINUTES)
  if max_uptime == 0:
    return None

  used = db.get_int(db.UPTIME_MINUTES) / max_uptime
  return max(0, round(100 * (1 - used)))

if __name__ == "__main__":
  command = sys.argv[1] if len(sys.argv) > 1 else ""

  if command == "tick":
    tick()
  elif command == "boot":
    boot()
  else:
    print("usage: python3 -m battery.uptime tick|boot")
    sys.exit(1)
