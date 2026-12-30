import asyncio
import logging
import os

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

if not TOKEN:
    raise RuntimeError("Set BOT_TOKEN in Render environment variables")

bot = Bot(TOKEN)
dp = Dispatcher()

def choices():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❤️ Ты мне тоже нравишься", callback_data="answer:mutual")],
        [InlineKeyboardButton(text="🥹 Мне очень приятно", callback_data="answer:kind")],
        [InlineKeyboardButton(text="💗 Хочу узнать тебя поближе", callback_data="answer:know")],
        [InlineKeyboardButton(text="🙈 Мне нужно подумать", callback_data="answer:think")],
    ])

@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "Привет, Кристюша! 💗\n\n"
        "Я приготовил для тебя небольшой сюрприз. Здесь нет правильных или неправильных ответов — "
        "просто нажимай дальше, если тебе интересно 😊",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Начать 💌", callback_data="begin")]
        ])
    )

@dp.callback_query(F.data == "begin")
async def begin(call: CallbackQuery):
    await call.answer()
    await call.message.edit_text(
        "Иногда самые приятные вещи начинаются с обычного общения.\n\n"
        "Мне нравится с тобой общаться, и я хотел сказать тебе кое-что важное."
    )
    await call.message.answer(
        "Почему именно ты?\n\n"
        "Потому что ты особенная по-своему, с тобой приятно разговаривать, "
        "а твоя улыбка умеет делать день лучше. 🌷"
    )
    await call.message.answer(
        "И ещё один маленький подарок — виртуальный букет! 💐\n\n"
        "А теперь самое главное…"
    )
    await call.message.answer(
        "Кристюша, ты мне очень нравишься. 💗\n\n"
        "Я не хочу торопить тебя или заставлять отвечать взаимностью. "
        "Мне просто хотелось честно сказать о своих чувствах. "
        "Какой бы ответ ты ни выбрала, я отнесусь к нему с уважением.",
        reply_markup=choices()
    )

@dp.callback_query(F.data.startswith("answer:"))
async def answer(call: CallbackQuery):
    key = call.data.split(":", 1)[1]
    labels = {
        "mutual": "❤️ Ты мне тоже нравишься",
        "kind": "🥹 Мне очень приятно",
        "know": "💗 Хочу узнать тебя поближе",
        "think": "🙈 Мне нужно подумать",
    }
    selected = labels.get(key, "Ответ не распознан")
    await call.answer("Спасибо за ответ 💗")
    await call.message.answer("Спасибо, что ответила честно. 💗")
    if ADMIN_ID:
        user = call.from_user
        who = f"@{user.username}" if user.username else user.full_name
        try:
            await bot.send_message(
                ADMIN_ID,
                f"Ответ Кристюши: {selected}\nОт: {who}\nTelegram ID: {user.id}"
            )
        except Exception:
            logging.exception("Не удалось отправить уведомление админу")

async def main():
    logging.basicConfig(level=logging.INFO)
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
