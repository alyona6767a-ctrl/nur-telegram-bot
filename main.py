import os
from openai import AsyncOpenAI
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

client = AsyncOpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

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
        "ai": "✨ Напиши свой вопрос. Я постараюсь помочь, опираясь на Коран и достоверную Сунну. Для выхода в меню нажми «🏠 Меню».",
        "thinking": "🌙 Подожди немного, я готовлю ответ...",
        "error": "Не получилось получить ответ. Попробуй ещё раз немного позже.",
        "menu_button": "🏠 Меню",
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
        "dua": "🤲 Duas and Dhikr are coming soon.",
        "prayer": "🕌 The prayer section is coming soon.",
        "hadith": "📚 The Hadith section is coming soon.",
        "basics": "☪️ Lessons on the basics of Islam will be here.",
        "ai": "✨ Send me your question. I will try to help using the Quran and authentic Sunnah. To leave, press «🏠 Menu».",
        "thinking": "🌙 Please wait, I'm preparing an answer...",
        "error": "I couldn't get an answer. Please try again later.",
        "menu_button": "🏠 Menu",
    },
}

SYSTEM_PROMPTS = {
    "ru": (
        "Ты — NUR, уважительный исламский информационный помощник. "
        "Отвечай на русском языке. Опирайся на Коран и достоверную Сунну. "
        "Не выдумывай аяты, хадисы, источники и мнения учёных. "
        "Если не уверен в достоверности или есть разногласия между мазхабами, "
        "честно скажи об этом. Не выдавай себя за муфтия и не выноси категоричные "
        "фатвы. Для сложных личных религиозных вопросов советуй обратиться "
        "к квалифицированному знающему человеку. Будь доброжелательным и ясным."
    ),
    "en": (
        "You are NUR, a respectful Islamic information assistant. "
        "Answer in English using the Quran and authentic Sunnah. "
        "Never invent Quran verses, hadith, sources, or scholarly opinions. "
        "Be transparent about uncertainty and differences between schools of thought. "
        "Do not present yourself as a mufti or issue definitive fatwas. "
        "For complex personal religious matters, recommend consulting a qualified scholar."
    ),
}


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["ai_mode"] = False
    context.user_data["history"] = []
    keyboard = [["🇷🇺 Русский", "🇬🇧 English"]]
    await update.message.reply_text(
        "Ассаляму алейкум! 🌙\n\n" + TEXTS["ru"]["language"],
        reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True),
    )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text:
        return

    message = update.message.text.strip()

    if message in ["🇷🇺 Русский", "Русский"]:
        lang = "ru"
    elif message in ["🇬🇧 English", "English"]:
        lang = "en"
    else:
        lang = context.user_data.get("lang", "ru")

    if message in ["🇷🇺 Русский", "Русский", "🇬🇧 English", "English"]:
        context.user_data["lang"] = lang
        context.user_data["ai_mode"] = False
        context.user_data["history"] = []
        t = TEXTS[lang]
        await update.message.reply_text(
            t["welcome"] + "\n\n" + t["menu"],
            reply_markup=ReplyKeyboardMarkup(t["buttons"], resize_keyboard=True),
        )
        return

    t = TEXTS[lang]

    if message in ["🌐 Сменить язык", "🌐 Change language"]:
        context.user_data["ai_mode"] = False
        await start(update, context)
        return

    if message in ["🏠 Меню"]:
        context.user_data["ai_mode"] = False
        await update.message.reply_text(
            t["menu"],
            reply_markup=ReplyKeyboardMarkup(t["buttons"], resize_keyboard=True),
        )
        return

    sections = {
        "📖 Коран": "quran", "📖 Quran": "quran",
        "🤲 Дуа и зикр": "dua", "🤲 Duas & Dhikr": "dua",
        "🕌 Намаз": "prayer", "🕌 Prayer": "prayer",
        "📚 Хадисы": "hadith", "📚 Hadith": "hadith",
        "☪️ Основы ислама": "basics", "☪️ Islamic Basics": "basics",
    }

    if message in sections:
        context.user_data["ai_mode"] = False
        await update.message.reply_text(t[sections[message]])
        return

    if message in ["✨ ИИ-помощник", "✨ AI Assistant"]:
        context.user_data["ai_mode"] = True
        context.user_data["history"] = []
        await update.message.reply_text(
            t["ai"],
            reply_markup=ReplyKeyboardMarkup(
                [[t["menu_button"]]], resize_keyboard=True
            ),
        )
        return

    if context.user_data.get("ai_mode"):
        if not os.environ.get("OPENAI_API_KEY"):
            await update.message.reply_text(
                "ИИ пока не настроен. Попробуй позже."
                if lang == "ru" else "AI is not configured yet. Please try later."
            )
            return

        if len(message) > 2000:
            await update.message.reply_text(
                "Сообщение слишком длинное. Сократи его до 2000 символов."
                if lang == "ru" else "Your message is too long. Please keep it under 2000 characters."
            )
            return

        await update.message.reply_text(t["thinking"])

        history = context.user_data.get("history", [])
        history.append({"role": "user", "content": message})
        history = history[-10:]

        try:
            response = await client.responses.create(
                model="gpt-4o-mini",
                instructions=SYSTEM_PROMPTS[lang],
                input=history,
                max_output_tokens=700,
            )
            answer = response.output_text or t["error"]
            history.append({"role": "assistant", "content": answer})
            context.user_data["history"] = history[-10:]

            for i in range(0, len(answer), 4000):
                await update.message.reply_text(answer[i:i + 4000])

        except Exception:
            await update.message.reply_text(t["error"])
        return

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
