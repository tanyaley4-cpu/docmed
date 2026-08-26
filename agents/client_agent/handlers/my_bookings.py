from aiogram import F, Router
from aiogram.types import CallbackQuery, Message

from agents.client_agent import booking_service
from agents.client_agent.keyboards import BTN_MY_BOOKINGS, bookings_keyboard

router = Router(name="my_bookings")


@router.message(F.text == BTN_MY_BOOKINGS)
async def show_my_bookings(message: Message, db_conn) -> None:
    client_id = booking_service.upsert_client(db_conn, telegram_id=message.from_user.id)
    bookings = booking_service.list_client_bookings(db_conn, client_id)
    if not bookings:
        await message.answer("У вас пока нет предстоящих записей.")
        return
    await message.answer("Ваши записи:", reply_markup=bookings_keyboard(bookings))


@router.callback_query(F.data.startswith("cancel:"))
async def cancel_booking(callback: CallbackQuery, db_conn) -> None:
    booking_id = int(callback.data.split(":", 1)[1])
    client_id = booking_service.upsert_client(db_conn, telegram_id=callback.from_user.id)
    try:
        booking_service.cancel_booking(db_conn, client_id, booking_id)
    except booking_service.BookingError as exc:
        await callback.answer(str(exc), show_alert=True)
        return

    bookings = booking_service.list_client_bookings(db_conn, client_id)
    if bookings:
        await callback.message.edit_text("Запись отменена. Ваши оставшиеся записи:", reply_markup=bookings_keyboard(bookings))
    else:
        await callback.message.edit_text("Запись отменена. Предстоящих записей больше нет.")
    await callback.answer()
