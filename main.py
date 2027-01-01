
import os
import logging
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
# LOGGING
# ----------------------------

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

logger = logging.getLogger(__name__)

# ----------------------------
# API SETTINGS
# ----------------------------

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

client = AsyncOpenAI(
    api_key=GROQ_API_KEY or "missing-groq-key",
    base_url="https://api.groq.com/openai/v1",
)

MODEL = "openai/gpt-oss-20b"

# Поддерживаем несколько возможных названий переменной токена
BOT_TOKEN = (
    os.getenv("TELEGRAM_BOT_TOKEN")
    or os.getenv("BOT_TOKEN")
    or os.getenv("TELEGRAM_TOKEN")
    or os.getenv("TOKEN")
)
# ----------------------------
# SUPABASE DATABASE
# ----------------------------

SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")


async def get_user_settings(telegram_id):
    if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
        return None

    headers = {
        "apikey": SUPABASE_SERVICE_ROLE_KEY,
        "Authorization": f"Bearer {SUPABASE_SERVICE_ROLE_KEY}",
    }

    params = {
        "select": "*",
        "telegram_id": f"eq.{telegram_id}",
    }

    async with httpx.AsyncClient(timeout=15) as session:
        response = await session.get(
            f"{SUPABASE_URL}/rest/v1/user_settings",
            headers=headers,
            params=params,
        )
        response.raise_for_status()
        rows = response.json()

    return rows[0] if rows else None


async def save_user_settings(telegram_id, **settings):
    if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
        return False

    headers = {
        "apikey": SUPABASE_SERVICE_ROLE_KEY,
        "Authorization": f"Bearer {SUPABASE_SERVICE_ROLE_KEY}",
        "Prefer": "resolution=merge-duplicates,return=minimal",
    }

    payload = {
        "telegram_id": telegram_id,
        **settings,
    }

    async with httpx.AsyncClient(timeout=15) as session:
        response = await session.post(
            f"{SUPABASE_URL}/rest/v1/user_settings",
            headers=headers,
            params={"on_conflict": "telegram_id"},
            json=payload,
        )
        response.raise_for_status()

    return True
# ----------------------------
# TEXTS
# ----------------------------
# ----------------------------
# SUPABASE DATABASE
# ----------------------------

SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")


async def get_user_settings(telegram_id):
    if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
        return None

    headers = {
        "apikey": SUPABASE_SERVICE_ROLE_KEY,
        "Authorization": f"Bearer {SUPABASE_SERVICE_ROLE_KEY}",
    }

    params = {
        "select": "*",
        "telegram_id": f"eq.{telegram_id}",
    }

    async with httpx.AsyncClient(timeout=15) as session:
        response = await session.get(
            f"{SUPABASE_URL}/rest/v1/user_settings",
            headers=headers,
            params=params,
        )
        response.raise_for_status()
        rows = response.json()

    return rows[0] if rows else None


async def save_user_settings(telegram_id, **settings):
    if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
        return False

    headers = {
        "apikey": SUPABASE_SERVICE_ROLE_KEY,
        "Authorization": f"Bearer {SUPABASE_SERVICE_ROLE_KEY}",
        "Prefer": "resolution=merge-duplicates,return=minimal",
    }

    payload = {
        "telegram_id": telegram_id,
        **settings,
    }

    async with httpx.AsyncClient(timeout=15) as session:
        response = await session.post(
            f"{SUPABASE_URL}/rest/v1/user_settings",
            headers=headers,
            params={"on_conflict": "telegram_id"},
            json=payload,
        )
        response.raise_for_status()

    return True
TEXTS = {
    "ru": {
        "welcome": (
            "Ассаляму алейкум! 🌙\n"
            "Добро пожаловать в NUR — помощник для мусульман."
        ),
        "language": "Выбери язык / Choose your language:",
        "menu": "Выбери раздел:",
        "buttons": [
            ["📖 Коран", "🤲 Дуа и зикр"],
            ["🕌 Намаз", "📚 Хадисы"],
            ["☪️ Основы ислама", "✨ ИИ-помощник"],
            ["🌐 Сменить язык"],
        ],
        "quran": "📖 Раздел Корана скоро появится в NUR.",
        "dua": "🤲 Раздел дуа и зикра скоро появится в NUR.",
        "prayer": "🕌 Раздел намаза скоро появится в NUR.",
        "hadith": "📚 Раздел хадисов скоро появится в NUR.",
        "basics": "☪️ Здесь будут уроки об основах ислама.",
        "ai": (
            "✨ Напиши свой вопрос.\n"
            "Я постараюсь помочь, опираясь на Коран "
            "и достоверную Сунну.\n\n"
            "Для выхода нажми «🏠 Меню»."
        ),
        "thinking": "🌙 Подожди немного, я готовлю ответ...",
        "error": (
            "Не получилось получить ответ. "
            "Попробуй ещё раз немного позже."
        ),
        "no_key": "ИИ пока не настроен. Попробуй позже.",
        "long": "Сообщение слишком длинное. Сократи его до 2000 символов.",
        "menu_button": "🏠 Меню",
    },

    "en": {
        "welcome": (
            "Assalamu alaikum! 🌙\n"
            "Welcome to NUR — a Muslim companion."
        ),
        "language": "Choose your language / Выбери язык:",
        "menu": "Choose a section:",
        "buttons": [
            ["📖 Quran", "🤲 Duas & Dhikr"],
            ["🕌 Prayer", "📚 Hadith"],
            ["☪️ Islamic Basics", "✨ AI Assistant"],
            ["🌐 Change language"],
        ],
        "quran": "📖 The Quran section is coming soon.",
        "dua": "🤲 Duas and Dhikr are coming soon.",
        "prayer": "🕌 The prayer section is coming soon.",
        "hadith": "📚 The Hadith section is coming soon.",
        "basics": "☪️ Lessons on the basics of Islam will be here.",
        "ai": (
            "✨ Send me your question.\n"
            "I will try to help using the Quran and authentic Sunnah.\n\n"
            "To leave, press «🏠 Menu»."
        ),
        "thinking": "🌙 Please wait, I'm preparing an answer...",
        "error": "I couldn't get an answer. Please try again later.",
        "no_key": "AI is not configured yet. Please try later.",
        "long": "Your message is too long. Please keep it under 2000 characters.",
        "menu_button": "🏠 Menu",
    },
}

# ----------------------------
# AI INSTRUCTIONS
# ----------------------------

SYSTEM_PROMPTS = {
    "ru": (
        "Ты — NUR, уважительный и доброжелательный ИИ-помощник. "
        "Отвечай на русском языке. Помогай с обычными вопросами "
        "и вопросами об исламе. В религиозных вопросах опирайся "
        "на Коран и достоверную Сунну. "
        "Не выдумывай аяты, хадисы, ссылки и мнения учёных. "
        "Если приводишь аят или хадис, указывай источник только "
        "если уверен в нём. Не выдавай догадки за достоверные сведения. "
        "Если есть разногласия между мазхабами, объясни это. "
        "Не называй себя муфтием и не выноси категоричные фетвы. "
        "Для сложных личных религиозных вопросов рекомендуй "
        "обратиться к квалифицированному знающему человеку. "
        "Отвечай понятно, спокойно и без осуждения."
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
        "a qualified scholar. Be clear, calm, and non-judgmental."
    ),
}

# ----------------------------
# START COMMAND
# ----------------------------

async def start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    context.user_data["ai_mode"] = False
    context.user_data["history"] = []

    keyboard = [
        ["🇷🇺 Русский", "🇬🇧 English"]
    ]

    await update.message.reply_text(
        "Ассаляму алейкум! 🌙\n\n"
        + TEXTS["ru"]["language"],
        reply_markup=ReplyKeyboardMarkup(
            keyboard,
            resize_keyboard=True
        ),
    )

# ----------------------------
# MESSAGE HANDLER
# ----------------------------

async def handle_message(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    if not update.message or not update.message.text:
        return

    message = update.message.text.strip()

    # Выбор языка
    if message in ["🇷🇺 Русский", "Русский"]:
        lang = "ru"

    elif message in ["🇬🇧 English", "English"]:
        lang = "en"

    else:
        lang = context.user_data.get("lang", "ru")

    if message in [
        "🇷🇺 Русский",
        "Русский",
        "🇬🇧 English",
        "English",
    ]:
        context.user_data["lang"] = lang
        context.user_data["ai_mode"] = False
        context.user_data["history"] = []

        t = TEXTS[lang]

        await update.message.reply_text(
            t["welcome"] + "\n\n" + t["menu"],
            reply_markup=ReplyKeyboardMarkup(
                t["buttons"],
                resize_keyboard=True
            ),
        )
        return

    t = TEXTS[lang]

    # Смена языка
    if message in [
        "🌐 Сменить язык",
        "🌐 Change language",
    ]:
        context.user_data["ai_mode"] = False
        await start(update, context)
        return

    # Главное меню
    if message in ["🏠 Меню", "🏠 Menu"]:
        context.user_data["ai_mode"] = False

        await update.message.reply_text(
            t["menu"],
            reply_markup=ReplyKeyboardMarkup(
                t["buttons"],
                resize_keyboard=True
            ),
        )
        return

    # Разделы бота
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

        await update.message.reply_text(
            t[sections[message]]
        )
        return

    # Включение ИИ
    if message in [
        "✨ ИИ-помощник",
        "✨ AI Assistant",
    ]:
        context.user_data["ai_mode"] = True
        context.user_data["history"] = []

        await update.message.reply_text(
            t["ai"],
            reply_markup=ReplyKeyboardMarkup(
                [[t["menu_button"]]],
                resize_keyboard=True
            ),
        )
        return

    # ----------------------------
    # AI CHAT
    # ----------------------------

    if context.user_data.get("ai_mode"):

        if not GROQ_API_KEY:
            await update.message.reply_text(t["no_key"])
            return

        if len(message) > 2000:
            await update.message.reply_text(t["long"])
            return

        await update.message.reply_text(t["thinking"])

        history = context.user_data.get("history", [])

        new_history = history + [
            {
                "role": "user",
                "content": message,
            }
        ]

        # Сохраняем последние сообщения для контекста
        new_history = new_history[-10:]

        messages = [
            {
                "role": "system",
                "content": SYSTEM_PROMPTS[lang],
            }
        ] + new_history

        try:
            response = await client.chat.completions.create(
                model=MODEL,
                messages=messages,
                max_completion_tokens=1800,
            )

            answer = (
                response.choices[0].message.content
                or t["error"]
            )

            new_history.append(
                {
                    "role": "assistant",
                    "content": answer,
                }
            )

            context.user_data["history"] = new_history[-10:]

            # Telegram ограничивает длину одного сообщения
            for i in range(0, len(answer), 4000):
                await update.message.reply_text(
                    answer[i:i + 4000]
                )

        except Exception:
            logger.exception("Groq API request failed")
            await update.message.reply_text(t["error"])

        return

    # Если пользователь не выбрал раздел
    await update.message.reply_text(t["menu"])

# ----------------------------
# RUN BOT
# ----------------------------

def main():
    if not BOT_TOKEN:
        raise RuntimeError(
            "Telegram bot token is missing. "
            "Set TELEGRAM_BOT_TOKEN or BOT_TOKEN."
        )

    application = (
        Application.builder()
        .token(BOT_TOKEN)
        .build()
    )

    application.add_handler(
        CommandHandler("start", start)
    )

    application.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            handle_message
        )
    )

    logger.info("NUR bot is starting...")

    application.run_polling()


if __name__ == "__main__":
    main()
