import asyncio
import logging
import os
from pathlib import Path

import aiosqlite
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import Message
from groq import AsyncGroq

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b").strip()
DB_PATH = os.getenv("DB_PATH", "nova_v2.sqlite3")
MAX_HISTORY = int(os.getenv("MAX_HISTORY", "16"))

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("nova")

bot = None
dp = Dispatcher()
groq = None

PERSONAS = {
    "обычный": "Ты NOVA — полезный, спокойный и понятный ИИ-помощник. Отвечай на русском, если пользователь пишет по-русски.",
    "дружелюбный": "Ты NOVA — дружелюбный собеседник. Пиши естественно, тепло и без лишней официальности.",
    "строгий": "Ты NOVA — требовательный, но уважительный наставник. Давай честные и конкретные ответы.",
    "креативный": "Ты NOVA — креативный помощник. Предлагай интересные идеи и нестандартные решения."
}

async def init_db():
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                user_id INTEGER PRIMARY KEY,
                persona TEXT NOT NULL DEFAULT 'обычный'
            )
        """)
        await db.commit()

async def get_persona(user_id: int) -> str:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT persona FROM settings WHERE user_id = ?", (user_id,))
        row = await cur.fetchone()
    return row[0] if row and row[0] in PERSONAS else "обычный"

async def get_history(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "SELECT role, content FROM messages WHERE user_id = ? ORDER BY id DESC LIMIT ?",
            (user_id, MAX_HISTORY)
        )
        rows = await cur.fetchall()
    return [{"role": role, "content": content} for role, content in reversed(rows)]

async def save_message(user_id: int, role: str, content: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO messages (user_id, role, content) VALUES (?, ?, ?)",
            (user_id, role, content)
        )
        await db.commit()

@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "Привет! Я NOVA 2.0 — ИИ-помощник на Groq.\n\n"
        "Просто напиши сообщение, и я отвечу.\n"
        "/new — новый диалог\n"
        "/character — выбрать характер\n"
        "/help — список команд"
    )

@dp.message(Command("help"))
async def help_command(message: Message):
    await message.answer(
        "Команды NOVA:\n"
        "/new — очистить историю диалога\n"
        "/character — выбрать стиль общения\n"
        "/help — помощь"
    )

@dp.message(Command("new"))
async def new_chat(message: Message):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM messages WHERE user_id = ?", (message.from_user.id,))
        await db.commit()
    await message.answer("История этого диалога очищена. Начинаем заново.")

@dp.message(Command("character"))
async def character(message: Message):
    await message.answer(
        "Выбери характер командой, например:\n"
        "/setcharacter дружелюбный\n\n"
        "Доступно: обычный, дружелюбный, строгий, креативный."
    )

@dp.message(Command("setcharacter"))
async def set_character(message: Message):
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) < 2:
        await message.answer("Напиши название: /setcharacter дружелюбный")
        return
    name = parts[1].strip().lower()
    if name not in PERSONAS:
        await message.answer("Такого характера нет. Доступно: " + ", ".join(PERSONAS))
        return
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO settings (user_id, persona) VALUES (?, ?) "
            "ON CONFLICT(user_id) DO UPDATE SET persona = excluded.persona",
            (message.from_user.id, name)
        )
        await db.commit()
    await message.answer(f"Характер NOVA изменён: {name}.")

@dp.message(F.text)
async def chat(message: Message):
    user_id = message.from_user.id
    prompt = (message.text or "").strip()
    if not prompt:
        return

    status = await message.answer("NOVA думает…")
    try:
        persona = await get_persona(user_id)
        history = await get_history(user_id)
        completion = await groq.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": PERSONAS[persona]},
                *history,
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=2048
        )
        answer = completion.choices[0].message.content or "Не получилось сформировать ответ."
        await save_message(user_id, "user", prompt)
        await save_message(user_id, "assistant", answer)
        if len(answer) <= 4000:
            await status.edit_text(answer)
        else:
            await status.edit_text(answer[:4000] + "\n\n(Ответ обрезан по лимиту Telegram.)")
    except Exception:
        log.exception("Ошибка ответа Groq")
        await status.edit_text(
            "Не получилось получить ответ от ИИ. Проверь GROQ_API_KEY и GROQ_MODEL в Railway."
        )

async def main():
    global bot, groq
    await init_db()
    while not (os.getenv("BOT_TOKEN", "").strip() and os.getenv("GROQ_API_KEY", "").strip()):
        log.warning("Ожидаю BOT_TOKEN и GROQ_API_KEY в переменных Railway.")
        await asyncio.sleep(30)
    bot = Bot(token=os.getenv("BOT_TOKEN", "").strip())
    groq = AsyncGroq(api_key=os.getenv("GROQ_API_KEY", "").strip())
    log.info("NOVA 2.0 запускается")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
