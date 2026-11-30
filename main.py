from telegram.TelegramBot import TelegramBot
from langauge.language import Language
import asyncio


py_bot = TelegramBot()
asyncio.run(py_bot.start_bot())