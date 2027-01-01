
import os
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

TEXTS = {
    "ru": {
        "welcome": "Ассаляму алейкум! 🌙\nДобро пожаловать в NUR — помощник для мусульман.",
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
        "ai": "✨ ИИ-помощник NUR скоро начнёт отвечать на вопросы с опорой на Коран и достоверную Сунну.",
    },
    "en": {
        "welcome": "Assalamu alaikum! 🌙\nWelcome to NUR — a Muslim companion.",
        "language": "Choose your language / Выбери язык:",
        "menu": "Choose a section:",
        "buttons": [
            ["📖 Quran", "🤲 Duas & Dhikr"],
            ["🕌 Prayer", "📚 Hadith"],
            ["☪️ Islamic Basics", "✨ AI Assistant"],
            ["🌐 Change language"],
        ],
        "quran": "📖 The Quran section is coming soon.",
        "dua": "🤲 Duas and Dhikr section is coming soon.",
        "prayer": "🕌 The prayer section is coming soon.",
        "hadith": "📚 The Hadith section is coming soon.",
        "basics": "☪️ Lessons on the basics of Islam will be here.",
        "ai": "✨ The NUR AI assistant will soon answer questions based on the Quran and authentic Sunnah.",
    },
}


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [["🇷🇺 Русский", "🇬🇧 English"]]
    await update.message.reply_text(
        "Ассаляму алейкум! 🌙\n\n" + TEXTS["ru"]["language"],
        reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True),
    )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message.text
    if message in ["🇷🇺 Русский", "Русский"]:
        lang = "ru"
    elif message in ["🇬🇧 English", "English"]:
        lang = "en"
    else:
        lang = context.user_data.get("lang", "ru")

    if message in ["🇷🇺 Русский", "Русский", "🇬🇧 English", "English"]:
        context.user_data["lang"] = lang
        t = TEXTS[lang]
        await update.message.reply_text(
            t["welcome"] + "\n\n" + t["menu"],
            reply_markup=ReplyKeyboardMarkup(t["buttons"], resize_keyboard=True),
        )
        return

    t = TEXTS[lang]

    if message in ["🌐 Сменить язык", "🌐 Change language"]:
        await start(update, context)
    elif message in ["📖 Коран", "📖 Quran"]:
        await update.message.reply_text(t["quran"])
    elif message in ["🤲 Дуа и зикр", "🤲 Duas & Dhikr"]:
        await update.message.reply_text(t["dua"])
    elif message in ["🕌 Намаз", "🕌 Prayer"]:
        await update.message.reply_text(t["prayer"])
    elif message in ["📚 Хадисы", "📚 Hadith"]:
        await update.message.reply_text(t["hadith"])
    elif message in ["☪️ Основы ислама", "☪️ Islamic Basics"]:
        await update.message.reply_text(t["basics"])
    elif message in ["✨ ИИ-помощник", "✨ AI Assistant"]:
        await update.message.reply_text(t["ai"])
    else:
        await update.message.reply_text(t["menu"])


def main():
    token = os.environ.get("BOT_TOKEN")
    if not token:
        raise RuntimeError("BOT_TOKEN is not configured")

    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.run_polling()


if __name__ == "__main__":
    main()
