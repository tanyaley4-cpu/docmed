from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message

from agents.client_agent import booking_service
from agents.client_agent.keyboards import MAIN_MENU

router = Router(name="start")


@router.message(CommandStart())
async def cmd_start(message: Message, db_conn) -> None:
    booking_service.upsert_client(
        db_conn,
        telegram_id=message.from_user.id,
        name=message.from_user.full_name,
    )
    await message.answer(
        "Привет! Я помогу записаться на занятие, посмотреть свои записи "
        "и отвечу на частые вопросы.\n\nВыберите действие:",
        reply_markup=MAIN_MENU,
    )
