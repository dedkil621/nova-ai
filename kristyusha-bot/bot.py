import logging
import os

from aiohttp import web
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import (
    Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton,
    ReplyKeyboardMarkup, KeyboardButton,
)
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application

TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", os.getenv("admin_id", "0")))
BASE_URL = os.getenv("RENDER_EXTERNAL_URL", "").rstrip("/")
WEBHOOK_PATH = "/webhook"
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "")

if not TOKEN:
    raise RuntimeError("Set BOT_TOKEN in Render environment variables")
if not BASE_URL:
    raise RuntimeError("RENDER_EXTERNAL_URL is missing")

bot = Bot(TOKEN)
dp = Dispatcher()


async def health(request: web.Request):
    return web.Response(text="Bot is running", status=200)


def choices():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❤️ Ты мне тоже нравишься", callback_data="answer:mutual")],
        [InlineKeyboardButton(text="🥹 Мне очень приятно", callback_data="answer:kind")],
        [InlineKeyboardButton(text="💗 Хочу узнать тебя поближе", callback_data="answer:know")],
        [InlineKeyboardButton(text="🙈 Мне нужно подумать", callback_data="answer:think")],
    ])


async def send_confession(message: Message):
    await message.answer(
        "Иногда самые приятные вещи начинаются с обычного общения.\n\n"
        "Мне нравится с тобой общаться, и я хотел сказать тебе кое-что важное."
    )
    await message.answer(
        "Почему именно ты?\n\n"
        "Потому что ты особенная по-своему, с тобой приятно разговаривать, "
        "а твоя улыбка умеет делать день лучше. 🌷"
    )
    await message.answer(
        "И ещё один маленький подарок — виртуальный букет! 💐\n\nА теперь самое главное…"
    )
    await message.answer(
        "Кристюша, ты мне очень нравишься. 💗\n\n"
        "Я не хочу торопить тебя или заставлять отвечать взаимностью. "
        "Мне просто хотелось честно сказать о своих чувствах. "
        "Какой бы ответ ты ни выбрала, я отнесусь к нему с уважением.",
        reply_markup=choices()
    )


@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "Привет, Кристюша! 💗\n\n"
        "Я приготовил для тебя небольшой сюрприз. Здесь нет правильных или неправильных ответов — "
        "просто нажимай дальше, если тебе интересно 😊",
        reply_markup=ReplyKeyboardMarkup(
            keyboard=[[KeyboardButton(text="Начать 💌")]],
            resize_keyboard=True,
            is_persistent=True,
        )
    )


@dp.message(F.text == "Начать 💌")
async def begin_text(message: Message):
    logging.info("START TEXT BUTTON received from user %s", message.from_user.id)
    await send_confession(message)


@dp.callback_query()
async def handle_buttons(call: CallbackQuery):
    data = call.data or ""
    logging.info("BUTTON CALLBACK received: %r from user %s", data, call.from_user.id)

    if data == "begin":
        await call.answer("Открываю 💗")
        await send_confession(call.message)
        return

    if data.startswith("answer:"):
        key = data.split(":", 1)[1]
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
        return

    await call.answer("Кнопка получена")
    await call.message.answer("Кнопка сработала, но команда не распознана. Напиши /start.")


async def on_startup(app: web.Application):
    me = await bot.get_me()
    logging.info("Telegram bot connected: @%s id=%s", me.username, me.id)
    await bot.set_webhook(
        url=f"{BASE_URL}{WEBHOOK_PATH}",
        secret_token=WEBHOOK_SECRET or None,
        drop_pending_updates=True,
    )
    info = await bot.get_webhook_info()
    logging.info("Webhook: %s pending=%s last_error=%s",
                 info.url, info.pending_update_count, info.last_error_message)


async def on_shutdown(app: web.Application):
    await bot.session.close()


def main():
    logging.basicConfig(level=logging.INFO)
    app = web.Application()
    app.router.add_get("/", health)
    app.router.add_get("/healthz", health)
    SimpleRequestHandler(
        dispatcher=dp,
        bot=bot,
        secret_token=WEBHOOK_SECRET or None,
    ).register(app, path=WEBHOOK_PATH)
    setup_application(app, dp, bot=bot)
    app.on_startup.append(on_startup)
    app.on_shutdown.append(on_shutdown)
    web.run_app(app, host="0.0.0.0", port=int(os.getenv("PORT", "10000")))


if __name__ == "__main__":
    main()
