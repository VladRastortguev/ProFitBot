import os

from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
DATABASE_URL = os.getenv("DATABASE_URL")

ADMIN_IDS = {
    int(user_id.strip())
    for user_id in os.getenv("ADMIN_IDS", "").split(",")
    if user_id.strip()
}

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN не указан")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL не указан")