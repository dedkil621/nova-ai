# NOVA 2.0 — Telegram bot

Новая версия бота в отдельной папке и отдельной ветке. Старый проект не изменяется.

## Возможности первой версии
- Telegram-бот на aiogram 3
- ответы через Groq
- сохранение истории диалога в SQLite
- команды /new, /character, /setcharacter
- четыре стиля общения
- настройки через переменные окружения

## Переменные Railway
Добавить в Variables сервиса:
- BOT_TOKEN — токен Telegram-бота
- GROQ_API_KEY — ключ Groq
- GROQ_MODEL — модель Groq, по умолчанию openai/gpt-oss-120b
- MAX_HISTORY — число сообщений контекста, по умолчанию 16
- DB_PATH — путь к SQLite-файлу; для постоянного хранения подключить Railway Volume и указать /data/nova_v2.sqlite3

## Запуск локально
Установить зависимости из requirements.txt, заполнить переменные окружения и выполнить:
python bot.py

Не добавляйте реальные токены и ключи в GitHub.
