from datetime import datetime, timedelta, timezone

import pytest

from agents.client_agent import booking_service
from agents.client_agent.db import get_connection, init_db
from agents.client_agent.faq import answer_faq


@pytest.fixture
def conn():
    connection = get_connection(":memory:")
    init_db(connection)
    yield connection
    connection.close()


def make_studio(conn, name="Тест-студия"):
    cur = conn.execute("INSERT INTO studios (name) VALUES (?)", (name,))
    conn.commit()
    return cur.lastrowid


def make_class(conn, studio_id, capacity=2, starts_in_minutes=60, title="Йога"):
    starts_at = (datetime.now(timezone.utc) + timedelta(minutes=starts_in_minutes)).isoformat()
    cur = conn.execute(
        "INSERT INTO classes (studio_id, title, starts_at, capacity) VALUES (?, ?, ?, ?)",
        (studio_id, title, starts_at, capacity),
    )
    conn.commit()
    return cur.lastrowid


def test_upsert_client_is_idempotent(conn):
    client_id_1 = booking_service.upsert_client(conn, telegram_id=111, name="Ольга")
    client_id_2 = booking_service.upsert_client(conn, telegram_id=111, name="Ольга Иванова")
    assert client_id_1 == client_id_2
    row = conn.execute("SELECT name FROM clients WHERE id = ?", (client_id_1,)).fetchone()
    assert row["name"] == "Ольга Иванова"


def test_book_class_respects_capacity(conn):
    studio_id = make_studio(conn)
    class_id = make_class(conn, studio_id, capacity=1)
    client_a = booking_service.upsert_client(conn, telegram_id=1)
    client_b = booking_service.upsert_client(conn, telegram_id=2)

    booking_service.book_class(conn, client_a, class_id)
    with pytest.raises(booking_service.BookingError):
        booking_service.book_class(conn, client_b, class_id)


def test_cannot_double_book_same_class(conn):
    studio_id = make_studio(conn)
    class_id = make_class(conn, studio_id, capacity=5)
    client_id = booking_service.upsert_client(conn, telegram_id=1)

    booking_service.book_class(conn, client_id, class_id)
    with pytest.raises(booking_service.BookingError):
        booking_service.book_class(conn, client_id, class_id)


def test_cancel_booking_frees_slot(conn):
    studio_id = make_studio(conn)
    class_id = make_class(conn, studio_id, capacity=1)
    client_a = booking_service.upsert_client(conn, telegram_id=1)
    client_b = booking_service.upsert_client(conn, telegram_id=2)

    booking_id = booking_service.book_class(conn, client_a, class_id)
    booking_service.cancel_booking(conn, client_a, booking_id)

    # После отмены место освобождается, второй клиент может записаться
    booking_service.book_class(conn, client_b, class_id)
    cls = conn.execute("SELECT booked_count FROM classes WHERE id = ?", (class_id,)).fetchone()
    assert cls["booked_count"] == 1


def test_rebooking_after_cancel_works(conn):
    studio_id = make_studio(conn)
    class_id = make_class(conn, studio_id, capacity=2)
    client_id = booking_service.upsert_client(conn, telegram_id=1)

    booking_id = booking_service.book_class(conn, client_id, class_id)
    booking_service.cancel_booking(conn, client_id, booking_id)
    new_booking_id = booking_service.book_class(conn, client_id, class_id)
    assert new_booking_id == booking_id  # переиспользуем ту же запись


def test_list_upcoming_classes_excludes_full_and_past(conn):
    studio_id = make_studio(conn)
    full_class = make_class(conn, studio_id, capacity=1, title="Полное")
    booking_service.book_class(conn, booking_service.upsert_client(conn, telegram_id=99), full_class)
    open_class = make_class(conn, studio_id, capacity=5, title="Свободное")
    past_class_id = make_class(conn, studio_id, capacity=5, starts_in_minutes=-60, title="Прошедшее")

    upcoming = booking_service.list_upcoming_classes(conn, studio_id=studio_id)
    ids = {row["id"] for row in upcoming}
    assert open_class in ids
    assert full_class not in ids
    assert past_class_id not in ids


def test_classes_needing_reminder_window(conn):
    studio_id = make_studio(conn)
    soon_class = make_class(conn, studio_id, starts_in_minutes=30)
    far_class = make_class(conn, studio_id, starts_in_minutes=300)
    client_id = booking_service.upsert_client(conn, telegram_id=1)
    booking_service.book_class(conn, client_id, soon_class)
    booking_service.book_class(conn, client_id, far_class)

    due = booking_service.classes_needing_reminder(conn, window_minutes=180)
    due_class_ids = {row["id"] for row in due}
    assert soon_class in due_class_ids
    assert far_class not in due_class_ids

    for row in due:
        booking_service.mark_reminded(conn, row["booking_id"])
    assert booking_service.classes_needing_reminder(conn, window_minutes=180) == []


def test_faq_matches_known_keywords():
    assert "Стоимость" in answer_faq("Сколько стоит абонемент?")
    assert answer_faq("расписание на завтра") is not None


def test_faq_returns_none_for_unknown_question():
    assert answer_faq("почему у меня болит спина после тренировки") is None
