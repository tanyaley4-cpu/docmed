"""Интеграция с Bitrix24 (входящий вебхук).

Пока BITRIX_WEBHOOK_URL не задан — вызовы логируются и ничего не делают.
Как получить вебхук: Битрикс24 -> Разработчикам -> Другое -> Входящий вебхук,
дать права на crm (лиды/сделки). URL вида
https://<домен>.bitrix24.ru/rest/<user_id>/<webhook_code>/
"""
import logging

import requests

from agents.client_agent.config import config

logger = logging.getLogger(__name__)


def _is_configured() -> bool:
    return bool(config.bitrix_webhook_url)


def create_lead(name: str | None, phone: str | None, telegram_id: int, comment: str = "") -> None:
    """Создать лид в Bitrix24. Не бросает исключения наружу."""
    if not _is_configured():
        logger.info("Bitrix24 не настроен, пропускаю создание лида для %s", telegram_id)
        return

    payload = {
        "fields": {
            "TITLE": name or f"Telegram {telegram_id}",
            "PHONE": [{"VALUE": phone, "VALUE_TYPE": "WORK"}] if phone else [],
            "COMMENTS": comment,
            "SOURCE_ID": "OTHER",
        }
    }
    try:
        resp = requests.post(f"{config.bitrix_webhook_url.rstrip('/')}/crm.lead.add.json", json=payload, timeout=10)
        resp.raise_for_status()
    except requests.RequestException:
        logger.exception("Не удалось создать лид в Bitrix24 для %s", telegram_id)
