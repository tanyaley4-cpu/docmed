"""Бизнес-логика клиентского агента: запись на занятия, отмена, напоминания, FAQ.

Модуль не зависит от Telegram/aiogram, поэтому легко тестируется напрямую
и может быть переиспользован другим интерфейсом (например, веб-виджетом записи).
"""
import sqlite3
from datetime import datetime, timedelta, timezone


class BookingError(Exception):
    """Ошибка бизнес-правила записи (нет мест, уже записан и т.п.)."""


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def upsert_client(conn: sqlite3.Connection, telegram_id: int, name: str | None = None, phone: str | None = None) -> int:
    row = conn.execute("SELECT id FROM clients WHERE telegram_id = ?", (telegram_id,)).fetchone()
    if row:
        if name or phone:
            conn.execute(
                "UPDATE clients SET name = COALESCE(?, name), phone = COALESCE(?, phone) WHERE id = ?",
                (name, phone, row["id"]),
            )
            conn.commit()
        return row["id"]
    cur = conn.execute(
        "INSERT INTO clients (telegram_id, name, phone, created_at) VALUES (?, ?, ?, ?)",
        (telegram_id, name, phone, _now_iso()),
    )
    conn.commit()
    return cur.lastrowid


def list_studios(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute("SELECT * FROM studios ORDER BY name").fetchall()


def list_upcoming_classes(conn: sqlite3.Connection, studio_id: int | None = None, limit: int = 20) -> list[sqlite3.Row]:
    now = _now_iso()
    if studio_id is not None:
        return conn.execute(
            """SELECT * FROM classes
               WHERE studio_id = ? AND starts_at > ? AND booked_count < capacity
               ORDER BY starts_at LIMIT ?""",
            (studio_id, now, limit),
        ).fetchall()
    return conn.execute(
        """SELECT * FROM classes
           WHERE starts_at > ? AND booked_count < capacity
           ORDER BY starts_at LIMIT ?""",
        (now, limit),
    ).fetchall()


def book_class(conn: sqlite3.Connection, client_id: int, class_id: int) -> int:
    cls = conn.execute("SELECT * FROM classes WHERE id = ?", (class_id,)).fetchone()
    if cls is None:
        raise BookingError("Занятие не найдено")
    if cls["booked_count"] >= cls["capacity"]:
        raise BookingError("Мест нет")

    existing = conn.execute(
        "SELECT * FROM bookings WHERE client_id = ? AND class_id = ?", (client_id, class_id)
    ).fetchone()
    if existing and existing["status"] == "confirmed":
        raise BookingError("Вы уже записаны на это занятие")

    try:
        if existing:
            conn.execute(
                "UPDATE bookings SET status = 'confirmed', created_at = ?, reminded = 0 WHERE id = ?",
                (_now_iso(), existing["id"]),
            )
            booking_id = existing["id"]
        else:
            cur = conn.execute(
                "INSERT INTO bookings (client_id, class_id, status, created_at) VALUES (?, ?, 'confirmed', ?)",
                (client_id, class_id, _now_iso()),
            )
            booking_id = cur.lastrowid
        conn.execute("UPDATE classes SET booked_count = booked_count + 1 WHERE id = ?", (class_id,))
        conn.commit()
    except sqlite3.Error:
        conn.rollback()
        raise
    return booking_id


def cancel_booking(conn: sqlite3.Connection, client_id: int, booking_id: int) -> None:
    booking = conn.execute(
        "SELECT * FROM bookings WHERE id = ? AND client_id = ?", (booking_id, client_id)
    ).fetchone()
    if booking is None:
        raise BookingError("Запись не найдена")
    if booking["status"] != "confirmed":
        raise BookingError("Запись уже отменена")

    conn.execute("UPDATE bookings SET status = 'cancelled' WHERE id = ?", (booking_id,))
    conn.execute(
        "UPDATE classes SET booked_count = MAX(booked_count - 1, 0) WHERE id = ?", (booking["class_id"],)
    )
    conn.commit()


def list_client_bookings(conn: sqlite3.Connection, client_id: int, upcoming_only: bool = True) -> list[sqlite3.Row]:
    query = """SELECT bookings.id AS booking_id, bookings.status, classes.*
               FROM bookings JOIN classes ON classes.id = bookings.class_id
               WHERE bookings.client_id = ? AND bookings.status = 'confirmed'"""
    params: list = [client_id]
    if upcoming_only:
        query += " AND classes.starts_at > ?"
        params.append(_now_iso())
    query += " ORDER BY classes.starts_at"
    return conn.execute(query, params).fetchall()


def classes_needing_reminder(conn: sqlite3.Connection, window_minutes: int) -> list[sqlite3.Row]:
    now = datetime.now(timezone.utc)
    horizon = (now + timedelta(minutes=window_minutes)).isoformat()
    now_iso = now.isoformat()
    return conn.execute(
        """SELECT bookings.id AS booking_id, bookings.client_id, clients.telegram_id, classes.*
           FROM bookings
           JOIN classes ON classes.id = bookings.class_id
           JOIN clients ON clients.id = bookings.client_id
           WHERE bookings.status = 'confirmed' AND bookings.reminded = 0
             AND classes.starts_at > ? AND classes.starts_at <= ?""",
        (now_iso, horizon),
    ).fetchall()


def mark_reminded(conn: sqlite3.Connection, booking_id: int) -> None:
    conn.execute("UPDATE bookings SET reminded = 1 WHERE id = ?", (booking_id,))
    conn.commit()


def log_handoff(conn: sqlite3.Connection, client_id: int, question: str) -> int:
    cur = conn.execute(
        "INSERT INTO handoffs (client_id, question, created_at) VALUES (?, ?, ?)",
        (client_id, question, _now_iso()),
    )
    conn.commit()
    return cur.lastrowid
