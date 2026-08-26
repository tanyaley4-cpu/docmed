-- Схема БД клиентского агента (сеть женских фитнес-студий)

CREATE TABLE IF NOT EXISTS studios (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    address TEXT,
    timezone TEXT NOT NULL DEFAULT 'Europe/Moscow'
);

CREATE TABLE IF NOT EXISTS trainers (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    studio_id INTEGER NOT NULL REFERENCES studios(id)
);

CREATE TABLE IF NOT EXISTS classes (
    id INTEGER PRIMARY KEY,
    studio_id INTEGER NOT NULL REFERENCES studios(id),
    trainer_id INTEGER REFERENCES trainers(id),
    title TEXT NOT NULL,
    starts_at TEXT NOT NULL,        -- ISO 8601, UTC
    duration_min INTEGER NOT NULL DEFAULT 60,
    capacity INTEGER NOT NULL,
    booked_count INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS clients (
    id INTEGER PRIMARY KEY,
    telegram_id INTEGER NOT NULL UNIQUE,
    name TEXT,
    phone TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY,
    client_id INTEGER NOT NULL REFERENCES clients(id),
    class_id INTEGER NOT NULL REFERENCES classes(id),
    status TEXT NOT NULL DEFAULT 'confirmed',   -- confirmed | cancelled
    created_at TEXT NOT NULL,
    reminded INTEGER NOT NULL DEFAULT 0,
    UNIQUE(client_id, class_id)
);

CREATE TABLE IF NOT EXISTS handoffs (
    id INTEGER PRIMARY KEY,
    client_id INTEGER NOT NULL REFERENCES clients(id),
    question TEXT NOT NULL,
    created_at TEXT NOT NULL,
    resolved INTEGER NOT NULL DEFAULT 0
);
