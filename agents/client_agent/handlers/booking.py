import asyncio

from aiogram import F, Router
from aiogram.types import CallbackQuery, Message

from agents.client_agent import booking_service
from agents.client_agent.integrations import amocrm, bitrix
from agents.client_agent.keyboards import BTN_BOOK, classes_keyboard, studios_keyboard

router = Router(name="booking")


@router.message(F.text == BTN_BOOK)
async def show_studios(message: Message, db_conn) -> None:
    studios = booking_service.list_studios(db_conn)
    if not studios:
        await message.answer("Студии пока не добавлены администратором.")
        return
    await message.answer("Выберите студию:", reply_markup=studios_keyboard(studios))


@router.callback_query(F.data == "studios")
async def back_to_studios(callback: CallbackQuery, db_conn) -> None:
    studios = booking_service.list_studios(db_conn)
    await callback.message.edit_text("Выберите студию:", reply_markup=studios_keyboard(studios))
    await callback.answer()


@router.callback_query(F.data.startswith("studio:"))
async def show_classes(callback: CallbackQuery, db_conn) -> None:
    studio_id = int(callback.data.split(":", 1)[1])
    classes = booking_service.list_upcoming_classes(db_conn, studio_id=studio_id)
    if not classes:
        await callback.answer("В этой студии пока нет свободных занятий", show_alert=True)
        return
    await callback.message.edit_text(
        "Выберите занятие (свободные места указаны):",
        reply_markup=classes_keyboard(classes),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("class:"))
async def confirm_booking(callback: CallbackQuery, db_conn) -> None:
    class_id = int(callback.data.split(":", 1)[1])
    client_id = booking_service.upsert_client(
        db_conn, telegram_id=callback.from_user.id, name=callback.from_user.full_name
    )
    try:
        booking_service.book_class(db_conn, client_id, class_id)
    except booking_service.BookingError as exc:
        await callback.answer(str(exc), show_alert=True)
        return

    await callback.message.edit_text("Готово! Вы записаны ✅ Напомню о занятии заранее.")
    await callback.answer()

    # Синхронизация с CRM не должна тормозить ответ клиенту — выносим в отдельный поток.
    asyncio.create_task(
        asyncio.to_thread(amocrm.sync_client, callback.from_user.full_name, None, callback.from_user.id)
    )
    asyncio.create_task(
        asyncio.to_thread(
            bitrix.create_lead, callback.from_user.full_name, None, callback.from_user.id, "Запись через Telegram-бота"
        )
    )
