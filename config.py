import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN        = os.getenv("BOT_TOKEN")
API_ID           = int(os.getenv("API_ID", 0))
API_HASH         = os.getenv("API_HASH")
MONGO_URI        = os.getenv("MONGO_URI")
ADMIN_IDS        = list(map(int, os.getenv("ADMIN_IDS", "0").split(",")))
SHORTLINK_API    = os.getenv("SHORTLINK_API", "")
SHORTLINK_BASE   = os.getenv("SHORTLINK_BASE", "")
AUTO_DELETE_TIME = int(os.getenv("AUTO_DELETE_TIME", 300))
OMDB_API_KEY     = os.getenv("OMDB_API_KEY", "")

POST_CHANNEL         = int(os.getenv("POST_CHANNEL", 0))
POST_CHANNEL_LINK    = os.getenv("POST_CHANNEL_LINK", "")
REQUEST_CHANNEL      = int(os.getenv("REQUEST_CHANNEL", 0))
REQUEST_CHANNEL_LINK = os.getenv("REQUEST_CHANNEL_LINK", "")
SUPPORT_LINK         = os.getenv("SUPPORT_LINK", "")
SUPPORT_NAME         = os.getenv("SUPPORT_NAME", "Support")
MAX_REQUESTS_PER_DAY = int(os.getenv("MAX_REQUESTS_PER_DAY", 3))

FORCE_SUB_CHANNELS = []
for i in range(1, 4):
    ch_id   = os.getenv(f"FORCE_SUB_{i}", "").strip()
    ch_link = os.getenv(f"FORCE_SUB_{i}_LINK", "").strip()
    ch_name = os.getenv(f"FORCE_SUB_{i}_NAME", f"Channel {i}").strip()
    if ch_id and ch_link:
        FORCE_SUB_CHANNELS.append({
            "id":   int(ch_id),
            "link": ch_link,
            "name": ch_name
        })
