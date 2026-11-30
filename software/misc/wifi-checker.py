# this is AI code

#!/usr/bin/env python3
import subprocess
import time
import logging

# --- CONFIGURATION ---
SSID = "DagMayne1" # change this to your SSID
INTERFACE = "wlan0"
CHECK_INTERVAL = 30  # Seconds between checks once connected
BOOT_GRACE_PERIOD = 15  # Seconds to wait at boot before intervening

logging.basicConfig(
    filename="/var/log/wifi_watchdog.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

def has_valid_ip():
    """Check if wlan0 has a non-loopback IPv4 address."""
    try:
        output = subprocess.check_output(
            ["ip", "-4", "addr", "show", INTERFACE], text=True
        )
        for line in output.splitlines():
            line = line.strip()
            if line.startswith("inet ") and not line.startswith("inet 127."):
                return True
    except subprocess.CalledProcessError:
        pass
    return False

def can_see_ssid():
    """Scan to verify the router SSID is currently reachable."""
    try:
        # Try nmcli first (Raspberry Pi OS Bookworm+)
        res = subprocess.run(
            ["nmcli", "-t", "-f", "SSID", "dev", "wifi", "list", "--rescan", "yes"],
            capture_output=True, text=True, timeout=15
        )
        if res.returncode == 0:
            return SSID in res.stdout.splitlines()
    except FileNotFoundError:
        pass

    # Fallback to iwlist for older OS versions (Bullseye/Buster)
    try:
        res = subprocess.run(
            ["iwlist", INTERFACE, "scan"],
            capture_output=True, text=True, timeout=15
        )
        return f'ESSID:"{SSID}"' in res.stdout
    except Exception as e:
        logging.error(f"Scan failed: {e}")
        return False

def reconnect():
    """Attempt to bring up the connection using nmcli or dhcpcd."""
    logging.warning(f"No IP on {INTERFACE}. Attempting to connect to {SSID}...")
    
    # 1. Try NetworkManager (Bookworm and newer)
    nm_check = subprocess.run(["which", "nmcli"], capture_output=True)
    if nm_check.returncode == 0:
        subprocess.run(["nmcli", "radio", "wifi", "on"], capture_output=True)
        res = subprocess.run(
            ["nmcli", "device", "wifi", "connect", SSID],
            capture_output=True, text=True
        )
        if res.returncode == 0:
            logging.info("Reconnected successfully via nmcli.")
            return
        else:
            logging.error(f"nmcli failed: {res.stderr.strip()}")

    # 2. Fallback for dhcpcd / wpa_supplicant (Bullseye and older)
    subprocess.run(["ip", "link", "set", INTERFACE, "down"], capture_output=True)
    time.sleep(2)
    subprocess.run(["ip", "link", "set", INTERFACE, "up"], capture_output=True)
    subprocess.run(["wpa_cli", "-i", INTERFACE, "reconfigure"], capture_output=True)
    subprocess.run(["systemctl", "restart", "dhcpcd"], capture_output=True)
    logging.info("Triggered wpa_cli reconfigure and dhcpcd restart.")

def main():
  logging.info("Wi-Fi watchdog started.")
  time.sleep(BOOT_GRACE_PERIOD)

  while True:
    if not has_valid_ip():
      if can_see_ssid():
        reconnect()
        time.sleep(10)  # Give DHCP time to assign an IP
      else:
        logging.info(f"SSID '{SSID}' not in range yet. Waiting...")
    time.sleep(CHECK_INTERVAL)

if __name__ == "__main__":
  main()