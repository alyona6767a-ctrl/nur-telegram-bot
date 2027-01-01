import os
import logging
from datetime import datetime, time
from zoneinfo import ZoneInfo

import httpx
from openai import AsyncOpenAI
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

# ----------------------------
# LOGGING AND SETTINGS
# ----------------------------

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

BOT_TOKEN = (
    os.getenv("TELEGRAM_BOT_TOKEN")
    or os.getenv("BOT_TOKEN")
    or os.getenv("TELEGRAM_TOKEN")
    or os.getenv("TOKEN")
)
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")

client = AsyncOpenAI(
    api_key=GROQ_API_KEY or "missing-groq-key",
    base_url="https://api.groq.com/openai/v1",
)
MODEL = "openai/gpt-oss-20b"

# AlAdhan official prayer-times API (free, no API key required).
# Documentation: https://aladhan.com/prayer-times-api
ALADHAN_URL = "https://api.aladhan.com/v1/timingsByCity"
PRAYERS = {
    "Fajr": "Ð¤Ð°Ð´Ð¶Ñ",
    "Dhuhr": "ÐÑÑÑ",
    "Asr": "ÐÑÑ",
    "Maghrib": "ÐÐ°Ð³ÑÐ¸Ð±",
    "Isha": "ÐÑÐ°",
}
METHODS = {
    1: "Karachi",
    2: "ISNA",
    3: "Muslim World League",
    4: "Umm al-Qura",
    5: "Egyptian",
    7: "Tehran",
    8: "Gulf",
    9: "Kuwait",
    10: "Qatar",
    11: "Singapore",
    12: "France",
    13: "Turkey",
    14: "Russia",
    15: "Moonsighting Committee",
}

TEXTS = {
    "ru": {
        "welcome": "ÐÑÑÐ°Ð»ÑÐ¼Ñ Ð°Ð»ÐµÐ¹ÐºÑÐ¼! ð\nÐÐ¾Ð±ÑÐ¾ Ð¿Ð¾Ð¶Ð°Ð»Ð¾Ð²Ð°ÑÑ Ð² NUR â Ð¿Ð¾Ð¼Ð¾ÑÐ½Ð¸Ðº Ð´Ð»Ñ Ð¼ÑÑÑÐ»ÑÐ¼Ð°Ð½.",
        "language": "ÐÑÐ±ÐµÑÐ¸ ÑÐ·ÑÐº / Choose your language:",
        "menu": "ÐÑÐ±ÐµÑÐ¸ ÑÐ°Ð·Ð´ÐµÐ»:",
        "buttons": [
            ["ð ÐÐ¾ÑÐ°Ð½", "ð¤² ÐÑÐ° Ð¸ Ð·Ð¸ÐºÑ"],
            ["ð ÐÐ°Ð¼Ð°Ð·", "ð Ð¥Ð°Ð´Ð¸ÑÑ"],
            ["âªï¸ ÐÑÐ½Ð¾Ð²Ñ Ð¸ÑÐ»Ð°Ð¼Ð°", "â¨ ÐÐ-Ð¿Ð¾Ð¼Ð¾ÑÐ½Ð¸Ðº"],
            ["ð Ð¡Ð¼ÐµÐ½Ð¸ÑÑ ÑÐ·ÑÐº"],
        ],
        "quran": "ð ÐÑÑ Ð´Ð½Ñ",
        "dua": "ð¤² ÐÑÐ° Ð¸ Ð·Ð¸ÐºÑ",
        "prayer": "ð Ð Ð°ÑÐ¿Ð¸ÑÐ°Ð½Ð¸Ðµ ÑÐ°ÑÑÑÐ¸ÑÑÐ²Ð°ÐµÑÑÑ ÑÐµÑÐµÐ· AlAdhan. ÐÐ»Ñ Ð½Ð°ÑÑÑÐ¾Ð¹ÐºÐ¸ Ð³Ð¾ÑÐ¾Ð´Ð° Ð¸ÑÐ¿Ð¾Ð»ÑÐ·ÑÐ¹ /setup. Ð£Ð²ÐµÐ´Ð¾Ð¼Ð»ÐµÐ½Ð¸Ñ: /notifications. Ð¡Ð²ÐµÑÑÐ¹ Ð²ÑÐµÐ¼Ñ Ñ Ð¼ÐµÑÑÐ½Ð¾Ð¹ Ð¼ÐµÑÐµÑÑÑ: Ð¼ÐµÑÐ¾Ð´Ñ ÑÐ°ÑÑÑÑÐ° Ð¼Ð¾Ð³ÑÑ Ð¾ÑÐ»Ð¸ÑÐ°ÑÑÑÑ.",
        "hadith": "ð Ð Ð°Ð·Ð´ÐµÐ» ÑÐ°Ð´Ð¸ÑÐ¾Ð² Ð±ÑÐ´ÐµÑ ÑÐ°ÑÑÐ¸ÑÑÑÑÑÑ. NUR Ð½Ðµ Ð±ÑÐ´ÐµÑ Ð²ÑÐ´ÑÐ¼ÑÐ²Ð°ÑÑ ÑÐ°Ð´Ð¸ÑÑ Ð¸ Ð¸Ñ Ð¸ÑÑÐ¾ÑÐ½Ð¸ÐºÐ¸.",
        "basics": "âªï¸ NUR Ð¾Ð¿Ð¸ÑÐ°ÐµÑÑÑ Ð½Ð° ÐÐ¾ÑÐ°Ð½ Ð¸ Ð´Ð¾ÑÑÐ¾Ð²ÐµÑÐ½ÑÑ Ð¡ÑÐ½Ð½Ñ. ÐÐ¾ ÑÐ¼Ð¾Ð»ÑÐ°Ð½Ð¸Ñ Ð´Ð»Ñ Ð²Ð¾Ð¿ÑÐ¾ÑÐ¾Ð² ÑÐ¸ÐºÑÐ° Ð¸ÑÐ¿Ð¾Ð»ÑÐ·ÑÐµÑÑÑ ÑÐ°Ð½Ð°ÑÐ¸ÑÑÐºÐ¸Ð¹ Ð¼Ð°Ð·ÑÐ°Ð±; Ð¿ÑÐ¸Ð·Ð½Ð°Ð½Ð½ÑÐµ ÑÐ°Ð·Ð½Ð¾Ð³Ð»Ð°ÑÐ¸Ñ Ð±ÑÐ´ÑÑ Ð¾Ð±Ð¾Ð·Ð½Ð°ÑÐ°ÑÑÑÑ.",
        "ai": "â¨ ÐÐ°Ð¿Ð¸ÑÐ¸ ÑÐ²Ð¾Ð¹ Ð²Ð¾Ð¿ÑÐ¾Ñ.\nÐ¯ Ð¿Ð¾ÑÑÐ°ÑÐ°ÑÑÑ Ð¿Ð¾Ð¼Ð¾ÑÑ, Ð¾Ð¿Ð¸ÑÐ°ÑÑÑ Ð½Ð° ÐÐ¾ÑÐ°Ð½ Ð¸ Ð´Ð¾ÑÑÐ¾Ð²ÐµÑÐ½ÑÑ Ð¡ÑÐ½Ð½Ñ.\n\nÐÐ»Ñ Ð²ÑÑÐ¾Ð´Ð° Ð½Ð°Ð¶Ð¼Ð¸ Â«ð  ÐÐµÐ½ÑÂ».",
        "thinking": "ð ÐÐ¾Ð´Ð¾Ð¶Ð´Ð¸ Ð½ÐµÐ¼Ð½Ð¾Ð³Ð¾, Ñ Ð³Ð¾ÑÐ¾Ð²Ð»Ñ Ð¾ÑÐ²ÐµÑ...",
        "error": "ÐÐµ Ð¿Ð¾Ð»ÑÑÐ¸Ð»Ð¾ÑÑ Ð¿Ð¾Ð»ÑÑÐ¸ÑÑ Ð¾ÑÐ²ÐµÑ. ÐÐ¾Ð¿ÑÐ¾Ð±ÑÐ¹ ÐµÑÑ ÑÐ°Ð· Ð½ÐµÐ¼Ð½Ð¾Ð³Ð¾ Ð¿Ð¾Ð·Ð¶Ðµ.",
        "no_key": "ÐÐ Ð¿Ð¾ÐºÐ° Ð½Ðµ Ð½Ð°ÑÑÑÐ¾ÐµÐ½. ÐÐ¾Ð¿ÑÐ¾Ð±ÑÐ¹ Ð¿Ð¾Ð·Ð¶Ðµ.",
        "long": "Ð¡Ð¾Ð¾Ð±ÑÐµÐ½Ð¸Ðµ ÑÐ»Ð¸ÑÐºÐ¾Ð¼ Ð´Ð»Ð¸Ð½Ð½Ð¾Ðµ. Ð¡Ð¾ÐºÑÐ°ÑÐ¸ ÐµÐ³Ð¾ Ð´Ð¾ 2000 ÑÐ¸Ð¼Ð²Ð¾Ð»Ð¾Ð².",
        "menu_button": "ð  ÐÐµÐ½Ñ",
        "ask_city": "ÐÐ°Ð¿Ð¸ÑÐ¸ Ð³Ð¾ÑÐ¾Ð´ Ð¸ ÑÑÑÐ°Ð½Ñ ÑÐµÑÐµÐ· Ð·Ð°Ð¿ÑÑÑÑ. ÐÐ°Ð¿ÑÐ¸Ð¼ÐµÑ: Ð¢Ð°ÑÐºÐµÐ½Ñ, Ð£Ð·Ð±ÐµÐºÐ¸ÑÑÐ°Ð½",
        "city_saved": "ÐÐ¾ÑÐ¾Ð´ ÑÐ¾ÑÑÐ°Ð½ÑÐ½: {city}\nÐ§Ð°ÑÐ¾Ð²Ð¾Ð¹ Ð¿Ð¾ÑÑ Ð¾Ð¿ÑÐµÐ´ÐµÐ»ÑÐ½ Ð°Ð²ÑÐ¾Ð¼Ð°ÑÐ¸ÑÐµÑÐºÐ¸: {tz}\nÐ£Ð²ÐµÐ´Ð¾Ð¼Ð»ÐµÐ½Ð¸Ñ Ð¾ Ð½Ð°Ð¼Ð°Ð·Ð°Ñ Ð²ÐºÐ»ÑÑÐµÐ½Ñ. ÐÐ·Ð¼ÐµÐ½Ð¸ÑÑ Ð½Ð°ÑÑÑÐ¾Ð¹ÐºÐ¸: /notifications",
        "bad_city": "ÐÐµ ÑÐ´Ð°Ð»Ð¾ÑÑ Ð¾Ð¿ÑÐµÐ´ÐµÐ»Ð¸ÑÑ ÑÐ°ÑÐ¿Ð¸ÑÐ°Ð½Ð¸Ðµ. ÐÑÐ¾Ð²ÐµÑÑ Ð½Ð°Ð¿Ð¸ÑÐ°Ð½Ð¸Ðµ Ð³Ð¾ÑÐ¾Ð´Ð° Ð¸ ÑÑÑÐ°Ð½Ñ Ð¸ Ð¿Ð¾Ð¿ÑÐ¾Ð±ÑÐ¹ ÐµÑÑ ÑÐ°Ð·: /setup",
        "setup_first": "Ð¡Ð½Ð°ÑÐ°Ð»Ð° Ð½Ð°ÑÑÑÐ¾Ð¹ Ð³Ð¾ÑÐ¾Ð´ ÐºÐ¾Ð¼Ð°Ð½Ð´Ð¾Ð¹ /setup.",
        "notifications_help": "ÐÐ°ÑÑÑÐ¾Ð¹ÐºÐ¸ ÑÐ²ÐµÐ´Ð¾Ð¼Ð»ÐµÐ½Ð¸Ð¹:\n/notifications on â Ð²ÐºÐ»ÑÑÐ¸ÑÑ Ð²ÑÐµ Ð¿ÑÑÑ\n/notifications off â Ð²ÑÐºÐ»ÑÑÐ¸ÑÑ Ð²ÑÐµ Ð¿ÑÑÑ\n/notifications fajr on|off\n/notifications dhuhr on|off\n/notifications asr on|off\n/notifications maghrib on|off\n/notifications isha on|off\n/digest on|off â ÐµÐ¶ÐµÐ´Ð½ÐµÐ²Ð½Ð°Ñ Ð¿Ð¾Ð´Ð±Ð¾ÑÐºÐ° Ð² 07:00",
        "digest_on": "ÐÐ¶ÐµÐ´Ð½ÐµÐ²Ð½Ð°Ñ Ð¿Ð¾Ð´Ð±Ð¾ÑÐºÐ° Ð² 07:00 Ð²ÐºÐ»ÑÑÐµÐ½Ð°.",
        "digest_off": "ÐÐ¶ÐµÐ´Ð½ÐµÐ²Ð½Ð°Ñ Ð¿Ð¾Ð´Ð±Ð¾ÑÐºÐ° Ð²ÑÐºÐ»ÑÑÐµÐ½Ð°.",
        "settings_saved": "ÐÐ°ÑÑÑÐ¾Ð¹ÐºÐ¸ ÑÐ¾ÑÑÐ°Ð½ÐµÐ½Ñ.",
        "asr_help": "ÐÑÐ¿Ð¾Ð»ÑÐ·ÑÐ¹ /asr hanafi Ð¸Ð»Ð¸ /asr standard.",
        "method_help": "ÐÐµÑÐ¾Ð´ ÑÐ°ÑÑÑÑÐ°: /method 3\nÐÐ¾ÑÑÑÐ¿Ð½ÑÐµ ÐºÐ¾Ð´Ñ: 1, 2, 3, 4, 5, 7â15. ÐÑÐ±Ð¸ÑÐ°Ð¹ Ð¼ÐµÑÐ¾Ð´ Ð¼ÐµÑÑÐ½Ð¾Ð³Ð¾ Ð¸ÑÐ»Ð°Ð¼ÑÐºÐ¾Ð³Ð¾ ÑÐµÐ½ÑÑÐ°.",
        "no_city": "ÐÐ¾ÑÐ¾Ð´ ÐµÑÑ Ð½Ðµ Ð½Ð°ÑÑÑÐ¾ÐµÐ½. ÐÑÐ¿Ð¾Ð»ÑÐ·ÑÐ¹ /setup.",
        "menu_hint": "ÐÑÐ±ÐµÑÐ¸ ÑÐ°Ð·Ð´ÐµÐ» Ð² Ð¼ÐµÐ½Ñ Ð¸Ð»Ð¸ Ð¸ÑÐ¿Ð¾Ð»ÑÐ·ÑÐ¹ /setup.",
    },
    "en": {
        "welcome": "Assalamu alaikum! ð\nWelcome to NUR â a Muslim companion.",
        "language": "Choose your language / ÐÑÐ±ÐµÑÐ¸ ÑÐ·ÑÐº:",
        "menu": "Choose a section:",
        "buttons": [
            ["ð Quran", "ð¤² Duas & Dhikr"],
            ["ð Prayer", "ð Hadith"],
            ["âªï¸ Islamic Basics", "â¨ AI Assistant"],
            ["ð Change language"],
        ],
        "quran": "ð Verse of the day",
        "dua": "ð¤² Duas and Dhikr",
        "prayer": "ð Prayer times are calculated through AlAdhan. Set your city with /setup. Alerts: /notifications. Please compare timings with your local mosque because calculation methods can differ.",
        "hadith": "ð The hadith section will grow. NUR will not invent hadith or references.",
        "basics": "âªï¸ NUR relies on the Quran and authentic Sunnah. Hanafi fiqh is the default unless another school is selected; recognized differences are explained.",
        "ai": "â¨ Send me your question.\nI will try to help using the Quran and authentic Sunnah.\n\nTo leave, press Â«ð  MenuÂ».",
        "thinking": "ð Please wait, I'm preparing an answer...",
        "error": "I couldn't get an answer. Please try again later.",
        "no_key": "AI is not configured yet. Please try later.",
        "long": "Your message is too long. Please keep it under 2000 characters.",
        "menu_button": "ð  Menu",
        "ask_city": "Send your city and country separated by a comma. Example: Tashkent, Uzbekistan",
        "city_saved": "City saved: {city}\nTimezone detected automatically: {tz}\nPrayer alerts are enabled. Change settings: /notifications",
        "bad_city": "Could not retrieve prayer times. Check the city and country spelling, then try /setup again.",
        "setup_first": "Set your city first with /setup.",
        "notifications_help": "Notification settings:\n/notifications on â enable all five\n/notifications off â disable all five\n/notifications fajr on|off\n/notifications dhuhr on|off\n/notifications asr on|off\n/notifications maghrib on|off\n/notifications isha on|off\n/digest on|off â daily digest at 07:00",
        "digest_on": "Daily digest at 07:00 is enabled.",
        "digest_off": "Daily digest is disabled.",
        "settings_saved": "Settings saved.",
        "asr_help": "Use /asr hanafi or /asr standard.",
        "method_help": "Calculation method: /method 3\nAvailable codes: 1, 2, 3, 4, 5, 7â15. Choose the method used by your local Islamic authority.",
        "no_city": "City is not configured yet. Use /setup.",
        "menu_hint": "Choose a menu section or use /setup.",
    },
}

# Existing AI instructions are preserved.
SYSTEM_PROMPTS = {
    "ru": (
        "Ð¢Ñ â NUR, ÑÐ²Ð°Ð¶Ð¸ÑÐµÐ»ÑÐ½ÑÐ¹ Ð¸ Ð´Ð¾Ð±ÑÐ¾Ð¶ÐµÐ»Ð°ÑÐµÐ»ÑÐ½ÑÐ¹ ÐÐ-Ð¿Ð¾Ð¼Ð¾ÑÐ½Ð¸Ðº. "
        "ÐÑÐ²ÐµÑÐ°Ð¹ Ð½Ð° ÑÑÑÑÐºÐ¾Ð¼ ÑÐ·ÑÐºÐµ. ÐÐ¾Ð¼Ð¾Ð³Ð°Ð¹ Ñ Ð¾Ð±ÑÑÐ½ÑÐ¼Ð¸ Ð²Ð¾Ð¿ÑÐ¾ÑÐ°Ð¼Ð¸ "
        "Ð¸ Ð²Ð¾Ð¿ÑÐ¾ÑÐ°Ð¼Ð¸ Ð¾Ð± Ð¸ÑÐ»Ð°Ð¼Ðµ. Ð ÑÐµÐ»Ð¸Ð³Ð¸Ð¾Ð·Ð½ÑÑ Ð²Ð¾Ð¿ÑÐ¾ÑÐ°Ñ Ð¾Ð¿Ð¸ÑÐ°Ð¹ÑÑ "
        "Ð½Ð° ÐÐ¾ÑÐ°Ð½ Ð¸ Ð´Ð¾ÑÑÐ¾Ð²ÐµÑÐ½ÑÑ Ð¡ÑÐ½Ð½Ñ. "
        "ÐÐµ Ð²ÑÐ´ÑÐ¼ÑÐ²Ð°Ð¹ Ð°ÑÑÑ, ÑÐ°Ð´Ð¸ÑÑ, ÑÑÑÐ»ÐºÐ¸ Ð¸ Ð¼Ð½ÐµÐ½Ð¸Ñ ÑÑÑÐ½ÑÑ. "
        "ÐÑÐ»Ð¸ Ð¿ÑÐ¸Ð²Ð¾Ð´Ð¸ÑÑ Ð°ÑÑ Ð¸Ð»Ð¸ ÑÐ°Ð´Ð¸Ñ, ÑÐºÐ°Ð·ÑÐ²Ð°Ð¹ Ð¸ÑÑÐ¾ÑÐ½Ð¸Ðº ÑÐ¾Ð»ÑÐºÐ¾ "
        "ÐµÑÐ»Ð¸ ÑÐ²ÐµÑÐµÐ½ Ð² Ð½ÑÐ¼. ÐÐµ Ð²ÑÐ´Ð°Ð²Ð°Ð¹ Ð´Ð¾Ð³Ð°Ð´ÐºÐ¸ Ð·Ð° Ð´Ð¾ÑÑÐ¾Ð²ÐµÑÐ½ÑÐµ ÑÐ²ÐµÐ´ÐµÐ½Ð¸Ñ. "
        "ÐÑÐ»Ð¸ ÐµÑÑÑ ÑÐ°Ð·Ð½Ð¾Ð³Ð»Ð°ÑÐ¸Ñ Ð¼ÐµÐ¶Ð´Ñ Ð¼Ð°Ð·ÑÐ°Ð±Ð°Ð¼Ð¸, Ð¾Ð±ÑÑÑÐ½Ð¸ ÑÑÐ¾. "
        "ÐÐµ Ð½Ð°Ð·ÑÐ²Ð°Ð¹ ÑÐµÐ±Ñ Ð¼ÑÑÑÐ¸ÐµÐ¼ Ð¸ Ð½Ðµ Ð²ÑÐ½Ð¾ÑÐ¸ ÐºÐ°ÑÐµÐ³Ð¾ÑÐ¸ÑÐ½ÑÐµ ÑÐµÑÐ²Ñ. "
        "ÐÐ»Ñ ÑÐ»Ð¾Ð¶Ð½ÑÑ Ð»Ð¸ÑÐ½ÑÑ ÑÐµÐ»Ð¸Ð³Ð¸Ð¾Ð·Ð½ÑÑ Ð²Ð¾Ð¿ÑÐ¾ÑÐ¾Ð² ÑÐµÐºÐ¾Ð¼ÐµÐ½Ð´ÑÐ¹ "
        "Ð¾Ð±ÑÐ°ÑÐ¸ÑÑÑÑ Ðº ÐºÐ²Ð°Ð»Ð¸ÑÐ¸ÑÐ¸ÑÐ¾Ð²Ð°Ð½Ð½Ð¾Ð¼Ñ Ð·Ð½Ð°ÑÑÐµÐ¼Ñ ÑÐµÐ»Ð¾Ð²ÐµÐºÑ. "
        "ÐÑÐ²ÐµÑÐ°Ð¹ Ð¿Ð¾Ð½ÑÑÐ½Ð¾, ÑÐ¿Ð¾ÐºÐ¾Ð¹Ð½Ð¾ Ð¸ Ð±ÐµÐ· Ð¾ÑÑÐ¶Ð´ÐµÐ½Ð¸Ñ. "
        "ÐÐ¸ÑÐ¸ Ð¿Ð¾Ð»Ð½ÑÐ¼Ð¸ ÑÐ°Ð·Ð²ÑÑÐ½ÑÑÑÐ¼Ð¸ Ð¿ÑÐµÐ´Ð»Ð¾Ð¶ÐµÐ½Ð¸ÑÐ¼Ð¸. ÐÐµ Ð¸ÑÐ¿Ð¾Ð»ÑÐ·ÑÐ¹ Markdown, "
        "Ð·Ð²ÑÐ·Ð´Ð¾ÑÐºÐ¸, ÑÐµÑÑÑÐºÐ¸, ÑÐ°Ð±Ð»Ð¸ÑÑ Ð¸ Ð´ÐµÐºÐ¾ÑÐ°ÑÐ¸Ð²Ð½Ð¾Ðµ ÑÐ¾ÑÐ¼Ð°ÑÐ¸ÑÐ¾Ð²Ð°Ð½Ð¸Ðµ."
    ),
    "en": (
        "You are NUR, a respectful and friendly AI assistant. "
        "Answer in English. Help with general questions and Islamic topics. "
        "For Islamic questions, rely on the Quran and authentic Sunnah. "
        "Never invent Quran verses, hadith, references, or scholarly opinions. "
        "Only provide a source when you are confident it is correct. "
        "Be transparent about uncertainty and differences between schools "
        "of thought. Do not present yourself as a mufti or issue definitive "
        "fatwas. For complex personal religious matters, recommend consulting "
        "a qualified scholar. Be clear, calm, and non-judgmental. "
        "Use complete, detailed sentences. Do not use Markdown, asterisks, "
        "headings, tables, or decorative formatting."
    ),
}

# ----------------------------
# SUPABASE DATABASE
# ----------------------------

def supabase_headers(prefer=None):
    headers = {
        "apikey": SUPABASE_SERVICE_ROLE_KEY,
        "Authorization": f"Bearer {SUPABASE_SERVICE_ROLE_KEY}",
    }
    if prefer:
        headers["Prefer"] = prefer
    return headers


async def get_user_settings(telegram_id):
    if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
        return None

    async with httpx.AsyncClient(timeout=20) as session:
        response = await session.get(
            f"{SUPABASE_URL}/rest/v1/user_settings",
            headers=supabase_headers(),
            params={"select": "*", "telegram_id": f"eq.{telegram_id}"},
        )
        response.raise_for_status()
        rows = response.json()

    return rows[0] if rows else None


async def save_user_settings(telegram_id, **settings):
    if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
        raise RuntimeError("Supabase environment variables are missing")

    payload = {"telegram_id": telegram_id, **settings}
    async with httpx.AsyncClient(timeout=20) as session:
        response = await session.post(
            f"{SUPABASE_URL}/rest/v1/user_settings",
            headers=supabase_headers("resolution=merge-duplicates,return=minimal"),
            params={"on_conflict": "telegram_id"},
            json=payload,
        )
        response.raise_for_status()


async def get_all_user_settings():
    if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
        return []

    async with httpx.AsyncClient(timeout=20) as session:
        response = await session.get(
            f"{SUPABASE_URL}/rest/v1/user_settings",
            headers=supabase_headers(),
            params={"select": "*"},
        )
        response.raise_for_status()
        return response.json()


# ----------------------------
# PRAYER TIMES
# ----------------------------

async def fetch_prayer_times(city, method=3, asr_method="hanafi"):
    parts = [part.strip() for part in city.split(",", 1)]
    if len(parts) != 2 or not all(parts):
        raise ValueError("Enter city and country separated by a comma")

    params = {
        "city": parts[0],
        "country": parts[1],
        "method": int(method),
        "school": 1 if asr_method == "hanafi" else 0,
    }

    async def request_for_date(date_string):
        async with httpx.AsyncClient(timeout=25) as session:
            response = await session.get(
                f"{ALADHAN_URL}/{date_string}",
                params=params,
            )
            response.raise_for_status()
            result = response.json()

        if result.get("code") != 200 or not result.get("data"):
            raise ValueError("Prayer time service returned no data")

        data = result["data"]
        timings = data.get("timings") or {}
        meta = data.get("meta") or {}
        required = ("Fajr", "Dhuhr", "Asr", "Maghrib", "Isha")
        if not all(key in timings for key in required):
            raise ValueError("Prayer time service response is missing prayer times")
        return timings, meta

    # First request discovers the city's timezone. If its local date differs
    # from UTC, request the correct local calendar date as well.
    utc_date = datetime.now(ZoneInfo("UTC")).strftime("%d-%m-%Y")
    timings, meta = await request_for_date(utc_date)
    timezone = meta.get("timezone") or "UTC"
    local_date = datetime.now(ZoneInfo(timezone)).strftime("%d-%m-%Y")

    if local_date != utc_date:
        timings, meta = await request_for_date(local_date)

    return timings, meta


def clean_time(value):
    return value.split(" ")[0].strip()


# ----------------------------
# NOTIFICATION SCHEDULING
# ----------------------------

def remove_jobs(application, prefix):
    for job in application.job_queue.jobs():
        if job.name and job.name.startswith(prefix):
            job.schedule_removal()


async def send_prayer_alert(context: ContextTypes.DEFAULT_TYPE):
    data = context.job.data
    names = {
        "Fajr": ("ÐÐ°ÑÑÑÐ¿Ð¸Ð»Ð¾ Ð²ÑÐµÐ¼Ñ Ð¤Ð°Ð´Ð¶ÑÐ° ð", "Fajr time has begun ð"),
        "Dhuhr": ("ÐÐ°ÑÑÑÐ¿Ð¸Ð»Ð¾ Ð²ÑÐµÐ¼Ñ ÐÑÑÑÐ° ð", "Dhuhr time has begun ð"),
        "Asr": ("ÐÐ°ÑÑÑÐ¿Ð¸Ð»Ð¾ Ð²ÑÐµÐ¼Ñ ÐÑÑÐ° ð", "Asr time has begun ð"),
        "Maghrib": ("ÐÐ°ÑÑÑÐ¿Ð¸Ð»Ð¾ Ð²ÑÐµÐ¼Ñ ÐÐ°Ð³ÑÐ¸Ð±Ð° ð", "Maghrib time has begun ð"),
        "Isha": ("ÐÐ°ÑÑÑÐ¿Ð¸Ð»Ð¾ Ð²ÑÐµÐ¼Ñ ÐÑÐ° ð", "Isha time has begun ð"),
    }
    lang = data.get("lang", "ru")
    await context.bot.send_message(
        chat_id=data["user_id"],
        text=names[data["prayer"]][0 if lang == "ru" else 1],
    )


async def schedule_today_prayers(application, settings):
    user_id = int(settings["telegram_id"])
    city = settings.get("city")
    if not city:
        return

    try:
        method = int(settings.get("calculation_method") or 3)
        asr_method = settings.get("asr_method") or "hanafi"
        timings, meta = await fetch_prayer_times(city, method, asr_method)
        timezone = meta.get("timezone") or settings.get("timezone") or "UTC"
        zone = ZoneInfo(timezone)
        now = datetime.now(zone)
        lang = settings.get("language") or "ru"

        remove_jobs(application, f"prayer_{user_id}_")

        for prayer in PRAYERS:
            if not settings.get(f"notify_{prayer.lower()}", True):
                continue

            hour, minute = map(int, clean_time(timings[prayer]).split(":")[:2])
            target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)

            # If today's prayer time has passed, it will not be sent late.
            if target <= now:
                continue

            application.job_queue.run_once(
                send_prayer_alert,
                when=target,
                data={"user_id": user_id, "prayer": prayer, "lang": lang},
                name=f"prayer_{user_id}_{prayer}",
            )

    except Exception:
        logger.exception("Could not schedule prayer alerts for user %s", user_id)


async def refresh_prayers(context: ContextTypes.DEFAULT_TYPE):
    user_id = int(context.job.data["user_id"])
    settings = await get_user_settings(user_id)
    if settings:
        await schedule_today_prayers(context.application, settings)


def build_daily_digest(settings, lang):
    timezone = settings.get("timezone") or "UTC"
    try:
        day_number = datetime.now(ZoneInfo(timezone)).timetuple().tm_yday
    except Exception:
        day_number = datetime.utcnow().timetuple().tm_yday

    verses = [
        ("ÐÐ¾Ð¸ÑÑÐ¸Ð½Ñ, Ð·Ð° ÑÑÐ³Ð¾ÑÑÑÑ â Ð¾Ð±Ð»ÐµÐ³ÑÐµÐ½Ð¸Ðµ.", "Indeed, with hardship comes ease.", "ÐÐ¾ÑÐ°Ð½, 94:6"),
        ("ÐÐ¾Ð¼Ð¸Ð½Ð°Ð¹ÑÐµ ÐÐµÐ½Ñ, Ð¸ Ð¯ Ð±ÑÐ´Ñ Ð¿Ð¾Ð¼Ð½Ð¸ÑÑ Ð¾ Ð²Ð°Ñ.", "Remember Me; I will remember you.", "ÐÐ¾ÑÐ°Ð½, 2:152"),
        ("ÐÐ»Ð»Ð°Ñ Ð½Ðµ Ð²Ð¾Ð·Ð»Ð°Ð³Ð°ÐµÑ Ð½Ð° Ð´ÑÑÑ ÑÐ²ÐµÑÑ ÐµÑ Ð²Ð¾Ð·Ð¼Ð¾Ð¶Ð½Ð¾ÑÑÐµÐ¹.", "Allah does not burden a soul beyond its capacity.", "ÐÐ¾ÑÐ°Ð½, 2:286"),
        ("Ð ÐÐ½ â Ð¢Ð¾Ñ, ÐÑÐ¾ Ð¿ÑÐ¸Ð½Ð¸Ð¼Ð°ÐµÑ Ð¿Ð¾ÐºÐ°ÑÐ½Ð¸Ðµ Ð¾Ñ Ð¡Ð²Ð¾Ð¸Ñ ÑÐ°Ð±Ð¾Ð².", "He is the One who accepts repentance from His servants.", "ÐÐ¾ÑÐ°Ð½, 42:25"),
        ("ÐÐ¾Ð¸ÑÑÐ¸Ð½Ðµ, ÑÐµÑÐ´ÑÐ° Ð½Ð°ÑÐ¾Ð´ÑÑ ÑÑÐ¿Ð¾ÐºÐ¾ÐµÐ½Ð¸Ðµ Ð² Ð¿Ð¾Ð¼Ð¸Ð½Ð°Ð½Ð¸Ð¸ ÐÐ»Ð»Ð°ÑÐ°.", "Surely, in the remembrance of Allah do hearts find comfort.", "ÐÐ¾ÑÐ°Ð½, 13:28"),
        ("Ð ÐÐ»Ð»Ð°Ñ â Ð»ÑÑÑÐ¸Ð¹ Ð¸Ð· Ð¾Ð±ÐµÑÐ¿ÐµÑÐ¸Ð²Ð°ÑÑÐ¸Ñ ÑÐ´ÐµÐ»Ð¾Ð¼.", "Allah is the Best of providers.", "ÐÐ¾ÑÐ°Ð½, 62:11"),
        ("ÐÑÐ¾ ÑÐ¿Ð¾Ð²Ð°ÐµÑ Ð½Ð° ÐÐ»Ð»Ð°ÑÐ°, ÑÐ¾Ð¼Ñ Ð´Ð¾ÑÑÐ°ÑÐ¾ÑÐ½Ð¾ ÐÐ³Ð¾.", "Whoever puts their trust in Allah, He is sufficient for them.", "ÐÐ¾ÑÐ°Ð½, 65:3"),
    ]
    verse = verses[(day_number - 1) % len(verses)]

    if lang == "ru":
        return (
            "ð ÐÑÑ Ð´Ð½Ñ\n"
            f"{verse[0]}\n{verse[2]}\n(Ð¡Ð¼ÑÑÐ»Ð¾Ð²Ð¾Ð¹ Ð¿ÐµÑÐµÐ²Ð¾Ð´)\n\n"
            "ï·º Ð¡Ð°Ð»Ð°Ð²Ð°Ñ: ÐÐ»Ð»Ð°ÑÑÐ¼Ð¼Ð° ÑÐ°Ð»Ð»Ð¸ Ð²Ð° ÑÐ°Ð»Ð»Ð¸Ð¼ âÐ°Ð»Ñ ÐÑÑÐ°Ð¼Ð¼Ð°Ð´.\n\n"
            "ð¤² ÐÐ¸ÐºÑ: Ð¡ÑÐ±ÑÐ°Ð½ÐÐ»Ð»Ð°Ñ â¢ ÐÐ»ÑÑÐ°Ð¼Ð´ÑÐ»Ð¸Ð»Ð»ÑÑ â¢ ÐÐ»Ð»Ð°ÑÑ ÐÐºÐ±Ð°Ñ\n"
            "ÐÑÐµÑÐ¸ÑÑ ÐÐ»Ð»Ð°Ñ â¢ Ð¥Ð²Ð°Ð»Ð° ÐÐ»Ð»Ð°ÑÑ â¢ ÐÐ»Ð»Ð°Ñ ÐÐµÐ»Ð¸Ðº."
        )

    return (
        "ð Verse of the day\n"
        f"{verse[1]}\n{verse[2]}\n(Meaning-based translation)\n\n"
        "ï·º Salawat: Allahumma salli wa sallim âala Muhammad.\n\n"
        "ð¤² Dhikr: SubhanAllah â¢ Alhamdulillah â¢ Allahu Akbar"
    )


async def send_daily_digest(context: ContextTypes.DEFAULT_TYPE):
    user_id = int(context.job.data["user_id"])
    settings = await get_user_settings(user_id)
    if not settings or not settings.get("digest_enabled", True):
        return

    lang = settings.get("language") or "ru"
    await context.bot.send_message(
        chat_id=user_id,
        text=build_daily_digest(settings, lang),
    )


async def setup_user_schedule(application, settings):
    user_id = int(settings["telegram_id"])
    timezone = settings.get("timezone")
    if not timezone:
        return

    try:
        zone = ZoneInfo(timezone)
    except Exception:
        logger.warning("Invalid timezone for user %s: %s", user_id, timezone)
        return

    remove_jobs(application, f"refresh_{user_id}_")
    remove_jobs(application, f"digest_{user_id}_")

    # Refresh prayer times shortly after midnight in the user's timezone.
    application.job_queue.run_daily(
        refresh_prayers,
        time=time(hour=0, minute=5, tzinfo=zone),
        days=tuple(range(7)),
        data={"user_id": user_id},
        name=f"refresh_{user_id}_prayers",
    )

    if settings.get("digest_enabled", True):
        application.job_queue.run_daily(
            send_daily_digest,
            time=time(hour=7, minute=0, tzinfo=zone),
            days=tuple(range(7)),
            data={"user_id": user_id},
            name=f"digest_{user_id}_daily",
        )

    await schedule_today_prayers(application, settings)


async def post_init(application: Application):
    try:
        users = await get_all_user_settings()
        for settings in users:
            await setup_user_schedule(application, settings)
        logger.info("Restored schedules for %s users", len(users))
    except Exception:
        logger.exception("Could not restore user schedules")


# ----------------------------
# BOT COMMANDS
# ----------------------------

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["ai_mode"] = False
    context.user_data["history"] = []

    try:
        settings = await get_user_settings(update.effective_user.id)
    except Exception:
        logger.exception("Could not load user settings")
        settings = None

    if settings and settings.get("language") in TEXTS:
        lang = settings["language"]
        context.user_data["lang"] = lang
        await update.message.reply_text(
            TEXTS[lang]["welcome"] + "\n\n" + TEXTS[lang]["menu"],
            reply_markup=ReplyKeyboardMarkup(TEXTS[lang]["buttons"], resize_keyboard=True),
        )
    else:
        await update.message.reply_text(
            "ÐÑÑÐ°Ð»ÑÐ¼Ñ Ð°Ð»ÐµÐ¹ÐºÑÐ¼! ð\n\n" + TEXTS["ru"]["language"],
            reply_markup=ReplyKeyboardMarkup(
                [["ð·ðº Ð ÑÑÑÐºÐ¸Ð¹", "ð¬ð§ English"]],
                resize_keyboard=True,
            ),
        )


async def setup_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get("lang", "ru")
    context.user_data["waiting_for_city"] = True
    await update.message.reply_text(TEXTS[lang]["ask_city"])


async def notifications_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get("lang", "ru")
    user_id = update.effective_user.id
    settings = await get_user_settings(user_id)

    if not settings:
        await update.message.reply_text(TEXTS[lang]["setup_first"])
        return

    prayer_keys = {
        "fajr": "notify_fajr",
        "dhuhr": "notify_dhuhr",
        "asr": "notify_asr",
        "maghrib": "notify_maghrib",
        "isha": "notify_isha",
    }
    args = context.args

    if len(args) == 1 and args[0].lower() in ("on", "off"):
        enabled = args[0].lower() == "on"
        updates = {key: enabled for key in prayer_keys.values()}
    elif (
        len(args) == 2
        and args[0].lower() in prayer_keys
        and args[1].lower() in ("on", "off")
    ):
        updates = {
            prayer_keys[args[0].lower()]: args[1].lower() == "on"
        }
    else:
        await update.message.reply_text(TEXTS[lang]["notifications_help"])
        return

    await save_user_settings(user_id, **updates)
    latest = await get_user_settings(user_id)
    if latest and latest.get("timezone"):
        await setup_user_schedule(context.application, latest)
    await update.message.reply_text(TEXTS[lang]["settings_saved"])


async def digest_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get("lang", "ru")
    if not context.args or context.args[0].lower() not in ("on", "off"):
        await update.message.reply_text(TEXTS[lang]["notifications_help"])
        return

    enabled = context.args[0].lower() == "on"
    await save_user_settings(update.effective_user.id, digest_enabled=enabled)
    settings = await get_user_settings(update.effective_user.id)
    if settings and settings.get("timezone"):
        await setup_user_schedule(context.application, settings)

    await update.message.reply_text(
        TEXTS[lang]["digest_on" if enabled else "digest_off"]
    )


async def asr_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get("lang", "ru")
    if not context.args or context.args[0].lower() not in ("hanafi", "standard"):
        await update.message.reply_text(TEXTS[lang]["asr_help"])
        return

    value = context.args[0].lower()
    await save_user_settings(update.effective_user.id, asr_method=value)
    settings = await get_user_settings(update.effective_user.id)
    if settings and settings.get("city"):
        await setup_user_schedule(context.application, settings)

    await update.message.reply_text(TEXTS[lang]["settings_saved"])


async def method_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get("lang", "ru")
    if not context.args:
        await update.message.reply_text(TEXTS[lang]["method_help"])
        return

    try:
        method = int(context.args[0])
    except ValueError:
        method = -1

    if method not in METHODS:
        await update.message.reply_text(TEXTS[lang]["method_help"])
        return

    # The Supabase column calculation_method is text.
    await save_user_settings(
        update.effective_user.id,
        calculation_method=str(method),
    )
    settings = await get_user_settings(update.effective_user.id)
    if settings and settings.get("city"):
        await setup_user_schedule(context.application, settings)

    await update.message.reply_text(TEXTS[lang]["settings_saved"])


# ----------------------------
# MESSAGE HANDLER
# ----------------------------

def plain_text_answer(value):
    """Remove common Markdown markers so Telegram replies stay plain text."""
    import re
    value = re.sub(r"```(?:[a-zA-Z0-9_-]+)?\s*([\s\S]*?)```", r"\1", value)
    value = re.sub(r"(?m)^\s{0,3}#{1,6}\s*", "", value)
    value = re.sub(r"\*\*(.*?)\*\*", r"\1", value)
    value = re.sub(r"__(.*?)__", r"\1", value)
    value = re.sub(r"(?<!\*)\*(?!\*)(.*?)\*(?!\*)", r"\1", value)
    value = re.sub(r"(?<!_)_(?!_)(.*?)_(?!_)", r"\1", value)
    value = re.sub(r"~~(.*?)~~", r"\1", value)
    return value.strip()


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text:
        return

    message = update.message.text.strip()
    user_id = update.effective_user.id

    # The user is entering a city and country after /setup or /timezone.
    if context.user_data.get("waiting_for_city"):
        context.user_data["waiting_for_city"] = False
        lang = context.user_data.get("lang", "ru")

        try:
            timings, meta = await fetch_prayer_times(
                message,
                method=3,
                asr_method="hanafi",
            )
            timezone = meta.get("timezone") or "UTC"

            await save_user_settings(
                user_id,
                city=message,
                timezone=timezone,
                latitude=meta.get("latitude"),
                longitude=meta.get("longitude"),
                calculation_method="3",
                asr_method="hanafi",
                digest_enabled=True,
                notify_fajr=True,
                notify_dhuhr=True,
                notify_asr=True,
                notify_maghrib=True,
                notify_isha=True,
            )

            settings = await get_user_settings(user_id)
            await setup_user_schedule(context.application, settings)
            await update.message.reply_text(
                TEXTS[lang]["city_saved"].format(city=message, tz=timezone)
            )
        except Exception:
            logger.exception("City setup failed for user %s", user_id)
            await update.message.reply_text(TEXTS[lang]["bad_city"])
        return

    # Language selection.
    if message in ["ð·ðº Ð ÑÑÑÐºÐ¸Ð¹", "Ð ÑÑÑÐºÐ¸Ð¹"]:
        lang = "ru"
        context.user_data["lang"] = lang
        context.user_data["ai_mode"] = False
        context.user_data["history"] = []
        await save_user_settings(user_id, language=lang)
        await update.message.reply_text(
            TEXTS[lang]["welcome"] + "\n\n" + TEXTS[lang]["menu"],
            reply_markup=ReplyKeyboardMarkup(TEXTS[lang]["buttons"], resize_keyboard=True),
        )
        return

    if message in ["ð¬ð§ English", "English"]:
        lang = "en"
        context.user_data["lang"] = lang
        context.user_data["ai_mode"] = False
        context.user_data["history"] = []
        await save_user_settings(user_id, language=lang)
        await update.message.reply_text(
            TEXTS[lang]["welcome"] + "\n\n" + TEXTS[lang]["menu"],
            reply_markup=ReplyKeyboardMarkup(TEXTS[lang]["buttons"], resize_keyboard=True),
        )
        return

    lang = context.user_data.get("lang", "ru")
    try:
        saved = await get_user_settings(user_id)
        if saved and saved.get("language") in TEXTS:
            lang = saved["language"]
            context.user_data["lang"] = lang
    except Exception:
        logger.exception("Could not retrieve language")

    t = TEXTS[lang]

    if message in ["ð Ð¡Ð¼ÐµÐ½Ð¸ÑÑ ÑÐ·ÑÐº", "ð Change language"]:
        context.user_data["ai_mode"] = False
        context.user_data["waiting_for_language"] = True
        await update.message.reply_text(
            TEXTS[lang]["language"],
            reply_markup=ReplyKeyboardMarkup(
                [["ð·ðº Ð ÑÑÑÐºÐ¸Ð¹", "ð¬ð§ English"]],
                resize_keyboard=True,
            ),
        )
        return

    if message in ["ð  ÐÐµÐ½Ñ", "ð  Menu"]:
        context.user_data["ai_mode"] = False
        await update.message.reply_text(
            t["menu"],
            reply_markup=ReplyKeyboardMarkup(t["buttons"], resize_keyboard=True),
        )
        return

    sections = {
        "ð ÐÐ¾ÑÐ°Ð½": "quran",
        "ð Quran": "quran",
        "ð¤² ÐÑÐ° Ð¸ Ð·Ð¸ÐºÑ": "dua",
        "ð¤² Duas & Dhikr": "dua",
        "ð ÐÐ°Ð¼Ð°Ð·": "prayer",
        "ð Prayer": "prayer",
        "ð Ð¥Ð°Ð´Ð¸ÑÑ": "hadith",
        "ð Hadith": "hadith",
        "âªï¸ ÐÑÐ½Ð¾Ð²Ñ Ð¸ÑÐ»Ð°Ð¼Ð°": "basics",
        "âªï¸ Islamic Basics": "basics",
    }

    if message in sections:
        context.user_data["ai_mode"] = False
        section = sections[message]

        if section == "quran":
            settings = await get_user_settings(user_id) or {}
            await update.message.reply_text(build_daily_digest(settings, lang))
        elif section == "dua":
            if lang == "ru":
                dua_text = (
                    "ð¤² Ð¡ÑÐ±ÑÐ°Ð½ÐÐ»Ð»Ð°Ñ â ÐÑÐµÑÐ¸ÑÑ ÐÐ»Ð»Ð°Ñ.\n"
                    "ÐÐ»ÑÑÐ°Ð¼Ð´ÑÐ»Ð¸Ð»Ð»ÑÑ â Ð¥Ð²Ð°Ð»Ð° ÐÐ»Ð»Ð°ÑÑ.\n"
                    "ÐÐ»Ð»Ð°ÑÑ ÐÐºÐ±Ð°Ñ â ÐÐ»Ð»Ð°Ñ ÐÐµÐ»Ð¸Ðº.\n\n"
                    "Ð­ÑÐ¾ Ð¸Ð·Ð²ÐµÑÑÐ½ÑÐµ ÑÐ¾ÑÐ¼Ñ Ð¿Ð¾Ð¼Ð¸Ð½Ð°Ð½Ð¸Ñ ÐÐ»Ð»Ð°ÑÐ°."
                )
            else:
                dua_text = (
                    "ð¤² SubhanAllah â Glory be to Allah.\n"
                    "Alhamdulillah â Praise be to Allah.\n"
                    "Allahu Akbar â Allah is the Greatest."
                )
            await update.message.reply_text(dua_text)
        else:
            await update.message.reply_text(t[section])
        return

    if message in ["â¨ ÐÐ-Ð¿Ð¾Ð¼Ð¾ÑÐ½Ð¸Ðº", "â¨ AI Assistant"]:
        context.user_data["ai_mode"] = True
        context.user_data["history"] = []
        await update.message.reply_text(
            t["ai"],
            reply_markup=ReplyKeyboardMarkup(
                [[t["menu_button"]]],
                resize_keyboard=True,
            ),
        )
        return

    # AI chat remains connected to Groq as before.
    if context.user_data.get("ai_mode"):
        if not GROQ_API_KEY:
            await update.message.reply_text(t["no_key"])
            return
        if len(message) > 2000:
            await update.message.reply_text(t["long"])
            return

        await update.message.reply_text(t["thinking"])
        history = context.user_data.get("history", [])
        new_history = (
            history + [{"role": "user", "content": message}]
        )[-10:]

        messages = [
            {"role": "system", "content": SYSTEM_PROMPTS[lang]}
        ] + new_history

        try:
            response = await client.chat.completions.create(
                model=MODEL,
                messages=messages,
                max_completion_tokens=1800,
            )
            answer = response.choices[0].message.content or t["error"]
            answer = plain_text_answer(answer)
            new_history.append({"role": "assistant", "content": answer})
            context.user_data["history"] = new_history[-10:]

            for index in range(0, len(answer), 4000):
                await update.message.reply_text(answer[index:index + 4000])
        except Exception:
            logger.exception("Groq API request failed")
            await update.message.reply_text(t["error"])
        return

    await update.message.reply_text(t["menu_hint"])


# ----------------------------
# RUN BOT
# ----------------------------

def repair_encoding(value):
    if not isinstance(value, str):
        return value

    try:
        return value.encode("latin1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return value


def repair_all_texts():
    for language, texts in TEXTS.items():
        for key, value in texts.items():
            if isinstance(value, str):
                texts[key] = repair_encoding(value)
            elif isinstance(value, list):
                texts[key] = [
                    repair_encoding(item) if isinstance(item, str) else item
                    for item in value
                ]

    for key, value in PRAYERS.items():
        PRAYERS[key] = repair_encoding(value)


repair_all_texts()
def main():
    if not BOT_TOKEN:
        raise RuntimeError(
            "Telegram bot token is missing. Set TELEGRAM_BOT_TOKEN or BOT_TOKEN."
        )

    if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
        logger.warning(
            "Supabase is not configured; user settings and notifications will not work."
        )

    application = (
        Application.builder()
        .token(BOT_TOKEN)
        .post_init(post_init)
        .build()
    )

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("setup", setup_command))
    application.add_handler(CommandHandler("timezone", setup_command))
    application.add_handler(CommandHandler("notifications", notifications_command))
    application.add_handler(CommandHandler("digest", digest_command))
    application.add_handler(CommandHandler("asr", asr_command))
    application.add_handler(CommandHandler("method", method_command))
    application.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            handle_message,
        )
    )

    logger.info("NUR bot is starting...")
    application.run_polling()


if __name__ == "__main__":
    main()
