#!/usr/bin/env python3
"""
Simple wrapper script to run the FIDO Telegram bot
"""
import sys
import os
from dotenv import load_dotenv

from loguru import logger

# Загружаем переменные из .env файла
load_dotenv()

# Настройка логирования
logger.remove()  # Удаляем стандартный обработчик

# Добавляем вывод в консоль с красивым форматом
logger.add(
    sys.stderr,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
    level="INFO"
)

# Добавляем запись в файл с ротацией
logger.add(
    "logs/fido_bot_{time:YYYY-MM-DD}.log",
    rotation="00:00",  # Новый файл каждый день в полночь
    retention="30 days",  # Хранить логи 30 дней
    compression="zip",  # Сжимать старые логи
    format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
    level="DEBUG"  # В файл пишем всё, включая DEBUG
)

logger.info("Starting FIDO Telegram Bot...")


def main():
    # Получаем токен из переменной окружения
    token = os.getenv('TELEGRAM_BOT_TOKEN')

    if not token:
        logger.error("=" * 60)
        logger.error("❌ ERROR: TELEGRAM_BOT_TOKEN not set!")
        logger.error("=" * 60)
        logger.error("\nYou need to set your Telegram bot token.\n")
        logger.error("Steps:")
        logger.error("1. Create a .env file in the project root")
        logger.error("2. Add the following line:")
        logger.error("   TELEGRAM_BOT_TOKEN=your_token_here")
        logger.error("\nAlternatively, set it as an environment variable:\n")

        if sys.platform == "win32":
            logger.error("   On Windows (Command Prompt):")
            logger.error("   set TELEGRAM_BOT_TOKEN=your_token_here")
            logger.error("   python run_bot.py\n")
            logger.error("   On Windows (PowerShell):")
            logger.error("   $env:TELEGRAM_BOT_TOKEN='your_token_here'")
            logger.error("   python run_bot.py\n")
        else:
            logger.error("   On Linux/Mac:")
            logger.error("   export TELEGRAM_BOT_TOKEN='your_token_here'")
            logger.error("   python3 run_bot.py\n")

        logger.error("=" * 60)
        return 1

    logger.info("=" * 60)
    logger.info("🎮 FIDO Life Simulator - Telegram Bot")
    logger.info("=" * 60)
    logger.info(f"✅ Token found: {token[:10]}...{token[-4:]}")
    logger.info("Starting bot... Press Ctrl+C to stop")
    logger.info("=" * 60)

    # Сеть: обход блокировки Telegram — поиск живого IP Bot API
    # (механизм из C:\prj\bot-translator-memorizer\main.py, см. tg_net.py;
    # при заданной переменной окружения PROXY используется прокси)
    try:
        import tg_net
        tg_net.install()
    except Exception as e:
        logger.warning(f"tg_net: сетевой обход не применён: {e}")

    # Import and run the bot
    try:
        from telegram_bot import main as bot_main
        logger.success("Bot module loaded successfully")
        bot_main()
    except KeyboardInterrupt:
        logger.warning("Bot stopped by user (Ctrl+C)")
        return 0
    except Exception as e:
        logger.exception(f"Fatal error occurred: {e}")
        return 1


if __name__ == '__main__':
    sys.exit(main())
