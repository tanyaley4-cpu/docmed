"""Фоновая задача напоминаний о занятиях."""
import logging
import sqlite3

from aiogram import Bot
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from agents.client_agent import booking_service
from agents.client_agent.config import config
from agents.client_agent.keyboards import format_class_time

logger = logging.getLogger(__name__)


async def send_reminders(bot: Bot, conn: sqlite3.Connection) -> None:
    due = booking_service.classes_needing_reminder(conn, config.reminder_window_minutes)
    for row in due:
        text = f"⏰ Напоминание: «{row['title']}» сегодня в {format_class_time(row['starts_at'])}. Ждём вас!"
        try:
            await bot.send_message(row["telegram_id"], text)
        except Exception:
            logger.exception("Не удалось отправить напоминание клиенту %s", row["telegram_id"])
            continue
        booking_service.mark_reminded(conn, row["booking_id"])


def start_scheduler(bot: Bot, conn: sqlite3.Connection) -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler()
    scheduler.add_job(send_reminders, "interval", seconds=config.reminder_poll_seconds, args=[bot, conn])
    scheduler.start()
    return scheduler
