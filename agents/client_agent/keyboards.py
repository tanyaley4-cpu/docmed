"""Общие клавиатуры и форматирование."""
from datetime import datetime

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

BTN_BOOK = "📅 Записаться"
BTN_MY_BOOKINGS = "📋 Мои записи"
BTN_FAQ = "❓ Вопросы"

MAIN_MENU = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text=BTN_BOOK)],
        [KeyboardButton(text=BTN_MY_BOOKINGS), KeyboardButton(text=BTN_FAQ)],
    ],
    resize_keyboard=True,
)


def format_class_time(starts_at_iso: str) -> str:
    dt = datetime.fromisoformat(starts_at_iso)
    return dt.strftime("%d.%m %H:%M")


def studios_keyboard(studios) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(text=s["name"], callback_data=f"studio:{s['id']}")] for s in studios]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def classes_keyboard(classes) -> InlineKeyboardMarkup:
    rows = []
    for c in classes:
        free = c["capacity"] - c["booked_count"]
        label = f"{format_class_time(c['starts_at'])} · {c['title']} · свободно {free}"
        rows.append([InlineKeyboardButton(text=label, callback_data=f"class:{c['id']}")])
    rows.append([InlineKeyboardButton(text="⬅️ Назад к студиям", callback_data="studios")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def bookings_keyboard(bookings) -> InlineKeyboardMarkup:
    rows = []
    for b in bookings:
        label = f"❌ Отменить: {format_class_time(b['starts_at'])} {b['title']}"
        rows.append([InlineKeyboardButton(text=label, callback_data=f"cancel:{b['booking_id']}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)
