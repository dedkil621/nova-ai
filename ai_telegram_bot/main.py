import asyncio
import logging
import os
from collections import defaultdict

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message
from groq import AsyncGroq

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
log = logging.getLogger("nova-ai")

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
ADMIN_ID = os.getenv("ADMIN_ID", "").strip()
MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN is missing in Railway Variables")
if not GROQ_API_KEY:
    raise RuntimeError("GROQ_API_KEY is missing in Railway Variables")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
ai = AsyncGroq(api_key=GROQ_API_KEY)
history = defaultdict(list)

SYSTEM_PROMPT = (
    "Ты NOVA AI — дружелюбный русскоязычный ИИ-помощник. "
    "Отвечай естественно, понятно и по делу. Если пользователь пишет по-русски, "
    "отвечай по-русски. Не выдумывай факты."
)


@dp.message(Command("start"))
async def start(message: Message):
    history.pop(message.from_user.id, None)
    await message.answer(
        "Привет! Я NOVA AI ✨\n"
        "Напиши мне сообщение — отвечу с помощью искусственного интеллекта.\n"
        "Команда /clear очищает историю диалога."
    )


@dp.message(Command("clear"))
async def clear(message: Message):
    history.pop(message.from_user.id, None)
    await message.answer("История диалога очищена.")


@dp.message(Command("id"))
async def get_id(message: Message):
    await message.answer(f"Твой Telegram ID: {message.from_user.id}")


@dp.message(F.text)
async def chat(message: Message):
    user_id = message.from_user.id
    prompt = message.text.strip()
    if not prompt:
        return

    if ADMIN_ID and prompt.startswith("/admin"):
        if str(user_id) != ADMIN_ID:
            await message.answer("Эта команда доступна только администратору.")
            return

    wait_message = await message.answer("Думаю…")
    dialog = history[user_id]
    dialog.append({"role": "user", "content": prompt})
    dialog[:] = dialog[-20:]

    try:
        response = await ai.chat.completions.create(
            model=MODEL,
            messages=[{"role": "system", "content": SYSTEM_PROMPT}, *dialog],
            temperature=0.7,
            max_tokens=2048,
        )
        answer = response.choices[0].message.content or "Не удалось получить ответ."
        dialog.append({"role": "assistant", "content": answer})
        dialog[:] = dialog[-20:]
        await wait_message.edit_text(answer[:4096])
        if len(answer) > 4096:
            for offset in range(4096, len(answer), 4096):
                await message.answer(answer[offset:offset + 4096])
    except Exception:
        log.exception("AI request failed")
        if dialog and dialog[-1].get("role") == "user":
            dialog.pop()
        await wait_message.edit_text(
            "Не получилось получить ответ от ИИ. Попробуй ещё раз чуть позже."
        )


@dp.message()
async def unsupported(message: Message):
    await message.answer("Пока я умею обрабатывать текстовые сообщения.")


async def main():
    log.info("Starting NOVA AI polling bot")
    await bot.delete_webhook(drop_pending_updates=True)
    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await ai.close()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
