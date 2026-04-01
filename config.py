import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///database.db")
ADMIN_IDS = list(map(int, os.getenv("ADMIN_IDS", "").split(","))) if os.getenv("ADMIN_IDS") else []
ADMIN_CHAT_ID = int(os.getenv("ADMIN_CHAT_ID", 0))

RATE_LIMIT_PER_HOUR_UNVERIFIED = int(os.getenv("RATE_LIMIT_PER_HOUR_UNVERIFIED", 100))
RATE_LIMIT_PER_HOUR_VERIFIED = int(os.getenv("RATE_LIMIT_PER_HOUR_VERIFIED", 200))