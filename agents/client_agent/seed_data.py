"""Заполняет БД демо-данными (студии и занятия), чтобы бот сразу можно было потрогать.

Запуск: python -m agents.client_agent.seed_data
"""
from datetime import datetime, timedelta, timezone

from agents.client_agent.config import config
from agents.client_agent.db import get_connection, init_db


def seed(conn) -> None:
    cur = conn.execute("INSERT INTO studios (name, address) VALUES (?, ?)", ("Студия на Тверской", "г. Москва, ул. Тверская, 1"))
    studio1 = cur.lastrowid
    cur = conn.execute("INSERT INTO studios (name, address) VALUES (?, ?)", ("Студия на Арбате", "г. Москва, ул. Арбат, 10"))
    studio2 = cur.lastrowid

    cur = conn.execute("INSERT INTO trainers (name, studio_id) VALUES (?, ?)", ("Анна Кузнецова", studio1))
    trainer1 = cur.lastrowid
    cur = conn.execute("INSERT INTO trainers (name, studio_id) VALUES (?, ?)", ("Мария Соколова", studio2))
    trainer2 = cur.lastrowid

    now = datetime.now(timezone.utc)
    classes = [
        (studio1, trainer1, "Пилатес", now + timedelta(hours=5), 60, 8),
        (studio1, trainer1, "Йога", now + timedelta(days=1, hours=2), 75, 10),
        (studio2, trainer2, "Стретчинг", now + timedelta(hours=8), 45, 6),
        (studio2, trainer2, "Функциональный тренинг", now + timedelta(days=2), 60, 12),
    ]
    for studio_id, trainer_id, title, starts_at, duration, capacity in classes:
        conn.execute(
            "INSERT INTO classes (studio_id, trainer_id, title, starts_at, duration_min, capacity) VALUES (?, ?, ?, ?, ?, ?)",
            (studio_id, trainer_id, title, starts_at.isoformat(), duration, capacity),
        )
    conn.commit()


if __name__ == "__main__":
    conn = get_connection(config.db_path)
    init_db(conn)
    seed(conn)
    print(f"Демо-данные добавлены в {config.db_path}")
