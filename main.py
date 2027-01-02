import os
BOT_TOKEN = (
    os.getenv("TELEGRAM_BOT_TOKEN")
    or os.getenv("BOT_TOKEN")
    or os.getenv("TELEGRAM_TOKEN")
    or os.getenv("TOKEN")
)
import logging
from datetime import datetime, time
from zoneinfo import ZoneInfo

import httpx
from openai import AsyncOpenAI
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton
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
    "Fajr": "Фаджр",
    "Dhuhr": "Зухр",
    "Asr": "Аср",
    "Maghrib": "Магриб",
    "Isha": "Иша",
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
    "welcome": "Ассаляму алейкум! 🤍\nДобро пожаловать в NUR — помощник для мусульман.",
    "language": "Выбери язык / Choose your language:",
    "menu": "Выбери раздел:",
    "buttons": [
        ["📖 Коран", "🤲 Дуа и зикр"],
        ["🕌 Намаз", "📚 Хадисы"],
        ["☪️ Основы ислама", "🖇️ ИИ-помощник"],
        ["📒 Сменить язык"],
    ],
    "quran": "🗓️ Аят дня",
    "dua": "🤲 Дуа и зикр",
    "prayer": "🕌 Расписание рассчитывается через AlAdhan. Для настройки города используй /setup. Уведомления: /notifications. Сверяй время с местной мечетью: методы расчёта могут отличаться.",
    "hadith": "📚 Раздел хадисов будет расширяться. NUR не будет выдумывать хадисы и их источники.",
    "basics": "☪️ NUR опирается на Коран и достоверную Сунну. По умолчанию для вопросов фикха используется ханафитский мазхаб; признанные разногласия будут обозначаться.",
    "ai": "✨ Напиши свой вопрос.\nЯ постараюсь помочь, опираясь на Коран и достоверную Сунну.\n\nДля выхода нажми «📜 Меню».",
    "thinking": "🤍 Подожди немного, я готовлю ответ...",
    "error": "Не получилось получить ответ. Попробуй ещё раз немного позже.",
    "no_key": "ИИ пока не настроен. Попробуй позже.",
    "long": "Сообщение слишком длинное. Сократи его до 2000 символов.",
    "menu_button": "📜 Меню",
    "ask_city": "Напиши город и страну через запятую. Например: Ташкент, Узбекистан",
    "city_saved": "Город сохранён: {city}\nЧасовой пояс определён автоматически: {tz}\nУведомления о намазах включены. Изменить настройки: /notifications",
    "bad_city": "Не удалось определить расписание. Проверь написание города и страны и попробуй ещё раз: /setup",
    "setup_first": "Сначала настрой город командой /setup.",
    "notifications_help": "Настройки уведомлений:\n/notifications on — включить все пять\n/notifications off — выключить все пять\n/notifications fajr on|off\n/notifications dhuhr on|off\n/notifications asr on|off\n/notifications maghrib on|off\n/notifications isha on|off\n/digest on|off — ежедневная подборка в 07:00",
    "digest_on": "Ежедневная подборка в 07:00 включена.",
    "digest_off": "Ежедневная подборка выключена.",
    "settings_saved": "Настройки сохранены.",
    "asr_help": "Используй /asr hanafi или /asr standard.",
    "method_help": "Метод расчёта: /method 3\nДоступные коды: 1, 2, 3, 4, 5, 7–15. Выбирай метод местного исламского центра.",
    "no_city": "Город ещё не настроен. Используй /setup.",
    "menu_hint": "Выбери раздел в меню или используй /setup.",
},
    "en": {
    "welcome": "Assalamu alaikum! 🤍\nWelcome to NUR — your Muslim companion.",
    "language": "Choose your language / Выбери язык:",
    "menu": "Choose a section:",
    "buttons": [
        ["📖 Quran", "🤲 Duas & Dhikr"],
        ["🕌 Prayer", "📚 Hadith"],
        ["☪️ Islamic Basics", "🖇️ AI Assistant"],
        ["📒 Change language"],
    ],
    "quran": "📖 Verse of the day",
    "dua": "🤲 Duas and Dhikr",
    "prayer": "🕌 Prayer times are calculated through AlAdhan. Set your city with /setup. Notifications: /notifications. Please compare the timings with your local mosque, as calculation methods may differ.",
    "hadith": "📚 The hadith section will grow. NUR will never invent hadiths or their sources.",
    "basics": "☪️ NUR relies on the Quran and authentic Sunnah. The Hanafi madhhab is used by default for fiqh questions; recognized differences of opinion will be explained.",
    "ai": "✨ Send me your question.\nI will try to help using the Quran and authentic Sunnah.\n\nTo leave, press «📜 Menu».",
    "thinking": "🤍 Please wait, I'm preparing an answer...",
    "error": "I couldn't get an answer. Please try again a little later.",
    "no_key": "AI is not configured yet. Please try again later.",
    "long": "Your message is too long. Please shorten it to 2000 characters or less.",
    "menu_button": "📜 Menu",
    "ask_city": "Send your city and country separated by a comma. Example: Tashkent, Uzbekistan",
    "city_saved": "City saved: {city}\nTimezone detected automatically: {tz}\nPrayer notifications are enabled. Change settings: /notifications",
    "bad_city": "Could not determine prayer times. Check the spelling of your city and country, then try again: /setup",
    "setup_first": "Please set your city first using /setup.",
    "notifications_help": "Notification settings:\n/notifications on — enable all five prayers\n/notifications off — disable all five prayers\n/notifications fajr on|off\n/notifications dhuhr on|off\n/notifications asr on|off\n/notifications maghrib on|off\n/notifications isha on|off\n/digest on|off — daily digest at 07:00",
    "digest_on": "Daily digest at 07:00 is enabled.",
    "digest_off": "Daily digest is disabled.",
    "settings_saved": "Settings saved.",
    "asr_help": "Use /asr hanafi or /asr standard.",
    "method_help": "Calculation method: /method 3\nAvailable codes: 1, 2, 3, 4, 5, 7–15. Choose the method used by your local Islamic authority.",
    "no_city": "Your city has not been configured yet. Use /setup.",
    "menu_hint": "Choose a section from the menu or use /setup.",
},
}   

# Existing AI instructions are preserved.
SYSTEM_PROMPTS = {
    "ru": (
        "Ты — NUR, уважительный и доброжелательный ИИ-помощник. "
        "Отвечай на русском языке. Помогай с обычными вопросами "
        "и вопросами об исламе. "
        "В религиозных вопросах опирайся на Коран и достоверную Сунну. "
        "По умолчанию используй ханафитский мазхаб в вопросах фикха. "
        "Учитывай признанные разногласия между мазхабами. "
        "Не выдумывай аяты, хадисы, ссылки и мнения учёных. "
        "Если приводишь аят или хадис, указывай источник только "
        "если уверен в его достоверности. "
        "Не выдавай догадки за достоверные сведения. "
        "Не называй себя муфтием и не выноси категоричные фетвы. "
        "Для сложных личных религиозных вопросов рекомендуй "
        "обратиться к квалифицированному знающему человеку. "
        "Отвечай понятно, спокойно и без осуждения. "
        "Пиши полными развёрнутыми предложениями. "
        "Не используй Markdown, звёздочки, решётки, таблицы "
        "и декоративное форматирование."
    ),
    "en": (
        "You are NUR, a respectful and friendly AI assistant. "
        "Answer in English. Help with general questions and Islamic topics. "
        "For Islamic questions, rely on the Quran and authentic Sunnah. "
        "Use the Hanafi madhhab by default for fiqh questions. "
        "Acknowledge recognized differences between schools of thought. "
        "Never invent Quran verses, hadith, references, or scholarly opinions. "
        "Only provide a source when you are confident it is correct. "
        "Be transparent about uncertainty. Do not present yourself as a mufti "
        "or issue definitive fatwas. For complex personal religious matters, "
        "recommend consulting a qualified scholar. "
        "Be clear, calm, and non-judgmental. "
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
        "Fajr": (
            "Наступило время Фаджра 🕌",
            "Fajr time has begun 🕌",
        ),
        "Dhuhr": (
            "Наступило время Зухра 🕌",
            "Dhuhr time has begun 🕌",
        ),
        "Asr": (
            "Наступило время Асра 🕌",
            "Asr time has begun 🕌",
        ),
        "Maghrib": (
            "Наступило время Магриба 🕌",
            "Maghrib time has begun 🕌",
        ),
        "Isha": (
            "Наступило время Иша 🕌",
            "Isha time has begun 🕌",
        ),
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
        day_number = datetime.now(
            ZoneInfo(timezone)
        ).timetuple().tm_yday
    except Exception:
        day_number = datetime.utcnow().timetuple().tm_yday

    verses = [
        (
            "Воистину, за тягостью наступает облегчение.",
            "Indeed, with hardship comes ease.",
            "Коран, 94:6",
        ),
        (
            "Поминайте Меня, и Я буду помнить о вас.",
            "Remember Me; I will remember you.",
            "Коран, 2:152",
        ),
        (
            "Аллах не возлагает на душу сверх её возможностей.",
            "Allah does not burden a soul beyond its capacity.",
            "Коран, 2:286",
        ),
        (
            "Он принимает покаяние от Своих рабов.",
            "He is the One who accepts repentance from His servants.",
            "Коран, 42:25",
        ),
        (
            "Сердца находят успокоение в поминании Аллаха.",
            "Surely, in the remembrance of Allah do hearts find comfort.",
            "Коран, 13:28",
        ),
        (
            "Аллах — Наилучший из дарующих удел.",
            "Allah is the Best of providers.",
            "Коран, 62:11",
        ),
        (
            "Тому, кто уповает на Аллаха, Его достаточно.",
            "Whoever puts their trust in Allah, He is sufficient for them.",
            "Коран, 65:3",
        ),
    ]

    verse = verses[(day_number - 1) % len(verses)]

    if lang == "ru":
        return (
            "🌙 Аят дня\n"
            f"{verse[0]}\n"
            f"{verse[2]}\n"
            "(Смысловой перевод)\n\n"
            "ﷺ Салават:\n"
            "Аллахумма салли ва саллим 'аля Мухаммад.\n\n"
            "🤲 Зикр:\n"
            "СубханАллах • Альхамдулиллях • Аллаху Акбар\n"
            "Пречист Аллах • Хвала Аллаху • Аллах Велик."
        )

    return (
        "🌙 Verse of the day\n"
        f"{verse[1]}\n"
        f"{verse[2]}\n"
        "(Meaning-based translation)\n\n"
        "ﷺ Salawat:\n"
        "Allahumma salli wa sallim 'ala Muhammad.\n\n"
        "🤲 Dhikr:\n"
        "SubhanAllah • Alhamdulillah • Allahu Akbar"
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
            reply_markup=ReplyKeyboardMarkup(
                TEXTS[lang]["buttons"],
                resize_keyboard=True,
            ),
        )
    else:
        await update.message.reply_text(
            TEXTS["ru"]["welcome"] + "\n\n" + TEXTS["ru"]["language"],
            reply_markup=ReplyKeyboardMarkup(
                [["🇷🇺 Русский", "🇬🇧 English"]],
                resize_keyboard=True,
            ),
        )

async def setup_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get("lang", "ru")
    context.user_data["waiting_for_city"] = True

    if lang == "ru":
        button_text = "📍 Отправить моё местоположение"
        message = (
            "Отправь своё местоположение кнопкой ниже "
            "или напиши город и страну."
        )
    else:
        button_text = "📍 Share my location"
        message = (
            "Share your location using the button below "
            "or type your city and country."
        )

    keyboard = ReplyKeyboardMarkup(
        [[KeyboardButton(button_text, request_location=True)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )

    await update.message.reply_text(
        message,
        reply_markup=keyboard,
    )
async def handle_location(update: Update, context: ContextTypes.DEFAULT_TYPE):
    location = update.message.location
    user_id = update.effective_user.id
    lang = context.user_data.get("lang", "ru")

    try:
        async with httpx.AsyncClient(timeout=20) as session:
            response = await session.get(
                "https://nominatim.openstreetmap.org/reverse",
                params={
                    "format": "jsonv2",
                    "lat": location.latitude,
                    "lon": location.longitude,
                    "zoom": 10,
                    "addressdetails": 1,
                },
                headers={"User-Agent": "NURTelegramBot/1.0"},
            )
            response.raise_for_status()
            result = response.json()

        address = result.get("address", {})

        city = next(
            (
                address.get(key)
                for key in ("city", "town", "village", "municipality")
                if address.get(key)
            ),
            None,
        )
        country = address.get("country")

        if not city or not country:
            raise ValueError("Could not identify city and country")

        city_name = f"{city}, {country}"

        timings, meta = await fetch_prayer_times(
            city_name,
            method=3,
            asr_method="hanafi",
        )

        timezone = meta.get("timezone") or "UTC"

        await save_user_settings(
            user_id,
            city=city_name,
            timezone=timezone,
            latitude=location.latitude,
            longitude=location.longitude,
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

        context.user_data["waiting_for_city"] = False

        await update.message.reply_text(
            TEXTS[lang]["city_saved"].format(
                city=city_name,
                tz=timezone,
            ),
            reply_markup=ReplyKeyboardMarkup(
                TEXTS[lang]["buttons"],
                resize_keyboard=True,
            ),
        )

    except Exception:
        logger.exception("Location setup failed for user %s", user_id)
        await update.message.reply_text(
            TEXTS[lang]["bad_city"]
        )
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

    # Language selection
    if message in ["🇷🇺 Русский", "Русский", "🇬🇧 English", "English"]:
        lang = "ru" if message in ["🇷🇺 Русский", "Русский"] else "en"
        context.user_data["lang"] = lang
        context.user_data["waiting_for_language"] = False
        context.user_data["ai_mode"] = False
        context.user_data["history"] = []

        try:
            await save_user_settings(user_id, language=lang)
        except Exception:
            logger.exception("Could not save user language")

        await update.message.reply_text(
            TEXTS[lang]["welcome"] + "\n\n" + TEXTS[lang]["menu"],
            reply_markup=ReplyKeyboardMarkup(
                TEXTS[lang]["buttons"],
                resize_keyboard=True,
            ),
        )
        return

    try:
        saved = await get_user_settings(user_id)
        if saved and saved.get("language") in TEXTS:
            lang = saved["language"]
            context.user_data["lang"] = lang
        else:
            lang = context.user_data.get("lang", "ru")
    except Exception:
        logger.exception("Could not retrieve language")
        lang = context.user_data.get("lang", "ru")

    t = TEXTS[lang]

    # Waiting for language selection
    if context.user_data.get("waiting_for_language"):
        await update.message.reply_text(
            t["language"],
            reply_markup=ReplyKeyboardMarkup(
                [["🇷🇺 Русский", "🇬🇧 English"]],
                resize_keyboard=True,
            ),
        )
        return

    # City setup
    if context.user_data.get("waiting_for_city"):
        context.user_data["waiting_for_city"] = False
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
                t["city_saved"].format(city=message, tz=timezone)
            )
        except Exception:
            logger.exception("City setup failed for user %s", user_id)
            await update.message.reply_text(t["bad_city"])
        return

    # Change language
    if message in ["📒 Сменить язык", "📒 Change language"]:
        context.user_data["ai_mode"] = False
        context.user_data["waiting_for_language"] = True
        await update.message.reply_text(
            t["language"],
            reply_markup=ReplyKeyboardMarkup(
                [["🇷🇺 Русский", "🇬🇧 English"]],
                resize_keyboard=True,
            ),
        )
        return

    # Main menu
    if message in ["📜 Меню", "📜 Menu"]:
        context.user_data["ai_mode"] = False
        await update.message.reply_text(
            t["menu"],
            reply_markup=ReplyKeyboardMarkup(
                t["buttons"],
                resize_keyboard=True,
            ),
        )
        return

    # Sections
    sections = {
        "📖 Коран": "quran",
        "📖 Quran": "quran",
        "🤲 Дуа и зикр": "dua",
        "🤲 Duas & Dhikr": "dua",
        "🕌 Намаз": "prayer",
        "🕌 Prayer": "prayer",
        "📚 Хадисы": "hadith",
        "📚 Hadith": "hadith",
        "☪️ Основы ислама": "basics",
        "☪️ Islamic Basics": "basics",
    }

    if message in sections:
        context.user_data["ai_mode"] = False
        section = sections[message]

        if section == "quran":
            settings = await get_user_settings(user_id) or {}
            await update.message.reply_text(
                build_daily_digest(settings, lang)
            )

        elif section == "dua":
            if lang == "ru":
                dua_text = (
                    "🤲 СубханАллах — Пречист Аллах.\n"
                    "Альхамдулиллях — Хвала Аллаху.\n"
                    "Аллаху Акбар — Аллах Велик.\n\n"
                    "Это известные формы поминания Аллаха."
                )
            else:
                dua_text = (
                    "🤲 SubhanAllah — Glory be to Allah.\n"
                    "Alhamdulillah — Praise be to Allah.\n"
                    "Allahu Akbar — Allah is the Greatest."
                )

            await update.message.reply_text(dua_text)
        else:
            await update.message.reply_text(t[section])

        return

    # AI assistant
    if message in ["🖇️ ИИ-помощник", "🖇️ AI Assistant"]:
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

    # AI conversation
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

            new_history.append(
                {"role": "assistant", "content": answer}
            )
            context.user_data["history"] = new_history[-10:]

            for index in range(0, len(answer), 4000):
                await update.message.reply_text(
                    answer[index:index + 4000]
                )

        except Exception:
            logger.exception("Groq API request failed")
            await update.message.reply_text(t["error"])

        return

    await update.message.reply_text(t["menu_hint"])

# ----------------------------
# RUN BOT
# ----------------------------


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
        filters.LOCATION,
        handle_location,
       )
   )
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
