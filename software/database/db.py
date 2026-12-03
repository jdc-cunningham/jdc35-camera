import os
import sqlite3
from paths import DB_PATH # next to captured_media/ so media and its records stay together

# keys in the kv table and their starting values
UPTIME_MINUTES = "uptime_minutes"           # minutes since boot, incremented by cron
MAX_UPTIME_MINUTES = "max_uptime_minutes"   # battery life measured by the last profile run
BATTERY_PROFILING = "battery_profiling"     # 1 while a profile run is in progress
MEDIA_COUNTER = "media_counter"             # last number used for a photo/video file

DEFAULTS = {
  UPTIME_MINUTES: 0,
  MAX_UPTIME_MINUTES: 0,
  BATTERY_PROFILING: 0,
  MEDIA_COUNTER: 0
}

# A new connection per call: the app (main + save threads) and the cron job
# are separate users of the file, and connections are cheap.
_initialized = False # table/defaults created once per process

def connect():
  global _initialized

  os.makedirs(os.path.dirname(DB_PATH), exist_ok=True) # first run: folder may not exist yet
  conn = sqlite3.connect(DB_PATH, timeout=5) # wait up to 5 s if cron holds the lock
  # WAL + FULL: every commit has reached the SD card before it returns, so a
  # power cut can't lose or corrupt a value (and can't reuse a media number)
  conn.execute("PRAGMA journal_mode=WAL")
  conn.execute("PRAGMA synchronous=FULL")

  if not _initialized:
    conn.execute("CREATE TABLE IF NOT EXISTS kv (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
    conn.executemany(
      "INSERT OR IGNORE INTO kv (key, value) VALUES (?, ?)",
      [(k, str(v)) for k, v in DEFAULTS.items()]
    )
    conn.commit()
    _initialized = True

  return conn

def get_int(key):
  conn = connect()
  try:
    row = conn.execute("SELECT value FROM kv WHERE key = ?", (key,)).fetchone()
  finally:
    conn.close()
  return int(row[0]) if row else 0

def set_value(key, value):
  conn = connect()
  try:
    with conn: # commits, or rolls back on error
      conn.execute("INSERT OR REPLACE INTO kv (key, value) VALUES (?, ?)", (key, str(value)))
  finally:
    conn.close()

# read-modify-write in one locked transaction, so the app and cron can't
# both read the same value and overwrite each other's increment
def increment(key, amount=1):
  conn = connect()
  try:
    conn.execute("BEGIN IMMEDIATE")
    row = conn.execute("SELECT value FROM kv WHERE key = ?", (key,)).fetchone()
    value = (int(row[0]) if row else 0) + amount
    conn.execute("INSERT OR REPLACE INTO kv (key, value) VALUES (?, ?)", (key, str(value)))
    conn.commit()
    return value
  except Exception:
    conn.rollback()
    raise
  finally:
    conn.close()
