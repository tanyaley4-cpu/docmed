"""Конфигурация клиентского агента. Все настройки берутся из переменных окружения (.env)."""
import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Config:
    bot_token: str = os.getenv("BOT_TOKEN", "")
    db_path: str = os.getenv("DB_PATH", "client_agent.db")
    reminder_window_minutes: int = int(os.getenv("REMINDER_WINDOW_MINUTES", "180"))
    reminder_poll_seconds: int = int(os.getenv("REMINDER_POLL_SECONDS", "300"))

    amocrm_base_url: str = os.getenv("AMOCRM_BASE_URL", "")
    amocrm_token: str = os.getenv("AMOCRM_TOKEN", "")

    bitrix_webhook_url: str = os.getenv("BITRIX_WEBHOOK_URL", "")


config = Config()
