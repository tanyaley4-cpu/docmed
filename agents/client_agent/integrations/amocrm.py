"""Интеграция с amoCRM.

Пока AMOCRM_BASE_URL / AMOCRM_TOKEN не заданы в .env — все вызовы просто
логируются и ничего не делают, бот работает полностью автономно на своей БД.
Как только реквизиты появятся, звонок в CRM происходит без изменений в коде бота.

Как получить токен: amoCRM -> Настройки -> Интеграции -> создать приватную
интеграцию -> Long-Lived Token. Базовый URL — https://<ваш_поддомен>.amocrm.ru.
"""
import logging

import requests

from agents.client_agent.config import config

logger = logging.getLogger(__name__)


def _is_configured() -> bool:
    return bool(config.amocrm_base_url and config.amocrm_token)


def sync_client(name: str | None, phone: str | None, telegram_id: int) -> None:
    """Создать/обновить контакт в amoCRM. Не бросает исключения наружу —
    сбой CRM не должен ломать запись клиента в боте."""
    if not _is_configured():
        logger.info("amoCRM не настроен, пропускаю синхронизацию клиента %s", telegram_id)
        return

    payload = [{
        "name": name or f"Telegram {telegram_id}",
        "custom_fields_values": [
            {"field_code": "PHONE", "values": [{"value": phone}]} if phone else None,
        ],
    }]
    payload[0]["custom_fields_values"] = [f for f in payload[0]["custom_fields_values"] if f]

    try:
        resp = requests.post(
            f"{config.amocrm_base_url}/api/v4/contacts",
            json=payload,
            headers={"Authorization": f"Bearer {config.amocrm_token}"},
            timeout=10,
        )
        resp.raise_for_status()
    except requests.RequestException:
        logger.exception("Не удалось синхронизировать клиента %s с amoCRM", telegram_id)
