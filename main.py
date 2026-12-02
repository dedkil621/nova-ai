import os
import runpy
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ARCHIVE = ROOT / "ai_telegram_bot_project.zip"
if not ARCHIVE.exists():
    raise FileNotFoundError("Не найден ai_telegram_bot_project.zip в корне репозитория")

with zipfile.ZipFile(ARCHIVE) as archive:
    archive.extractall(ROOT)

PROJECT = ROOT / "ai_telegram_bot"
if not (PROJECT / "main.py").exists():
    raise FileNotFoundError("В архиве не найдена папка ai_telegram_bot с main.py")

sys.path.insert(0, str(PROJECT))
os.chdir(PROJECT)
runpy.run_path(str(PROJECT / "main.py"), run_name="__main__")
