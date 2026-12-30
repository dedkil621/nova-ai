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


def envelope_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🌷 Конверт №1"), KeyboardButton(text="✨ Конверт №2")],
            [KeyboardButton(text="💌 Конверт №3")],
        ],
        resize_keyboard=True,
        is_persistent=True,
    )


def reveal_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="Открыть главный конверт 💗")]],
        resize_keyboard=True,
        is_persistent=True,
    )


def choices():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="❤️ Ты мне тоже нравишься")],
            [KeyboardButton(text="🥹 Мне очень приятно")],
            [KeyboardButton(text="💗 Хочу узнать тебя поближе")],
            [KeyboardButton(text="🙈 Мне нужно подумать")],
        ],
        resize_keyboard=True,
        is_persistent=True,
    )


async def send_confession(message: Message):
    await message.answer(
        "🎮 **МИНИ-КВЕСТ: ТРИ КОНВЕРТА**\n\n"
        "Кристюша, у тебя есть три конверта. В каждом спрятана маленькая часть сюрприза. "
        "Выбирай любой — порядок не важен 😊",
        reply_markup=envelope_keyboard(),
        parse_mode="Markdown",
    )


@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "Привет, Кристюша! 💗\n\n"
        "Для тебя приготовлен маленький интерактивный сюрприз. "
        "Это займёт всего минуту, а в конце будет кое-что важное 😊",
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




@dp.message(F.text.in_({"🌷 Конверт №1", "✨ Конверт №2", "💌 Конверт №3"}))
async def open_envelope(message: Message):
    notes = {
        "🌷 Конверт №1": "🌷 **Первый конверт — тёплые слова**\\n\\nС тобой даже обычный разговор может стать приятным воспоминанием.",
        "✨ Конверт №2": "✨ **Второй конверт — маленький секрет**\\n\\nИногда человек сам не замечает, сколько хорошего приносит окружающим. Ты как раз такая.",
        "💌 Конверт №3": "💌 **Третий конверт — подсказка**\\n\\nЭтот сюрприз придумал человек, которому ты действительно небезразлична.",
    }
    logging.info("ENVELOPE TEXT received: %s", message.text)
    await message.answer(notes[message.text], parse_mode="Markdown")
    await message.answer("Остался главный конверт. Открыть его?", reply_markup=reveal_keyboard())


@dp.message(F.text == "Открыть главный конверт 💗")
async def open_final(message: Message):
    logging.info("FINAL ENVELOPE TEXT received from %s", message.from_user.id)
    await message.answer(
        "💗 **ГЛАВНЫЙ КОНВЕРТ**\\n\\n"
        "Кристюша, я хочу сказать прямо: ты мне очень нравишься. "
        "Мне приятно с тобой общаться, и я хотел, чтобы ты об этом знала.\\n\\n"
        "Не нужно отвечать сразу или чувствовать себя обязанной. "
        "Любой твой честный ответ будет принят с уважением.",
        reply_markup=choices(),
        parse_mode="Markdown",
    )


@dp.message(F.text.in_({
    "❤️ Ты мне тоже нравишься",
    "🥹 Мне очень приятно",
    "💗 Хочу узнать тебя поближе",
    "🙈 Мне нужно подумать",
}))
async def answer_text(message: Message):
    selected = message.text
    logging.info("ANSWER TEXT received: %s from %s", selected, message.from_user.id)
    await message.answer("Спасибо, что ответила честно. 💗")
    if ADMIN_ID:
        user = message.from_user
        who = f"@{user.username}" if user.username else user.full_name
        try:
            await bot.send_message(ADMIN_ID, f"Ответ Кристюши: {selected}\\nОт: {who}\\nTelegram ID: {user.id}")
        except Exception:
            logging.exception("Не удалось отправить уведомление админу")


@dp.callback_query()
async def handle_buttons(call: CallbackQuery):
    data = call.data or ""
    logging.info("BUTTON CALLBACK received: %r from user %s", data, call.from_user.id)

    if data.startswith("envelope:"):
        number = data.split(":", 1)[1]
        notes = {
            "1": "🌷 **Первый конверт — тёплые слова**\n\nС тобой даже обычный разговор может стать приятным воспоминанием.",
            "2": "✨ **Второй конверт — маленький секрет**\n\nИногда человек сам не замечает, сколько хорошего приносит окружающим. Ты как раз такая.",
            "3": "💌 **Третий конверт — подсказка**\n\nЭтот сюрприз придумал человек, которому ты действительно небезразлична.",
        }
        await call.answer("Конверт открыт 💗")
        await call.message.answer(notes.get(number, "Конверт пустой 🙈"))
        await call.message.answer(
            "Остался главный конверт. Открыть его?",
            reply_markup=reveal_keyboard()
        )
        return

    if data == "reveal:final":
        await call.answer("Самое важное внутри 💗")
        await call.message.answer(
            "💗 **ГЛАВНЫЙ КОНВЕРТ**\n\n"
            "Кристюша, я хочу сказать прямо: ты мне очень нравишься. "
            "Мне приятно с тобой общаться, и я хотел, чтобы ты об этом знала.\n\n"
            "Не нужно отвечать сразу или чувствовать себя обязанной. "
            "Любой твой честный ответ будет принят с уважением.",
            reply_markup=choices(),
            parse_mode="Markdown",
        )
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
        await call.answer("Ответ принят 💗")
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

    if data == "begin":
        await call.answer("Открываю 💗")
        await send_confession(call.message)
        return

    await call.answer("Кнопка получена")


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
