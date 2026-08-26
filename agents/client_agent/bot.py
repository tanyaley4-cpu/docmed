"""Точка входа клиентского агента. Запуск: python -m agents.client_agent.bot"""
import asyncio
import logging

from aiogram import Bot, Dispatcher

from agents.client_agent.config import config
from agents.client_agent.db import get_connection, init_db
from agents.client_agent.handlers import register_handlers
from agents.client_agent.scheduler import start_scheduler

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)


async def main() -> None:
    if not config.bot_token:
        raise SystemExit("BOT_TOKEN не задан. Скопируйте .env.example в .env и укажите токен бота.")

    conn = get_connection(config.db_path)
    init_db(conn)

    bot = Bot(token=config.bot_token)
    dp = Dispatcher()
    dp["db_conn"] = conn
    register_handlers(dp)

    scheduler = start_scheduler(bot, conn)
    logger.info("Клиентский агент запущен")
    try:
        await dp.start_polling(bot)
    finally:
        scheduler.shutdown()
        conn.close()


if __name__ == "__main__":
    asyncio.run(main())
