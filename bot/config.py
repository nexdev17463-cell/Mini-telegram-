# bot/config.py
import os

API_ID = int(os.environ["API_ID"])
API_HASH = os.environ["API_HASH"]
BOT_TOKEN = os.environ["BOT_TOKEN"]
SESSION_KEY = os.environ["SESSION_KEY"]

# Optional — agar set hai to /session sirf isi user_id ko dikhega.
# Agar nahi set (0), sabko dikhega — testing ke liye.
OWNER_ID = int(os.environ.get("OWNER_ID", "0"))

# Port allocation base — each user gets a block of 3 ports
BASE_VNC_PORT = 5900
BASE_NOVNC_PORT = 6080
BASE_DISPLAY = 99
MAX_USERS = 6
