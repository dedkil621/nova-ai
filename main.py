import os
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT / "ai_telegram_bot"
ENTRYPOINT = PROJECT / "main.py"

if not ENTRYPOINT.is_file():
    raise FileNotFoundError(f"Не найден файл запуска: {ENTRYPOINT}")

sys.path.insert(0, str(PROJECT))
os.chdir(PROJECT)
runpy.run_path(str(ENTRYPOINT), run_name="__main__")
