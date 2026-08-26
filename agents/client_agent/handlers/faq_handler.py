from aiogram import Router
from aiogram.types import Message

from agents.client_agent import booking_service
from agents.client_agent.faq import answer_faq

router = Router(name="faq")


@router.message()
async def handle_any_text(message: Message, db_conn) -> None:
    """Catch-all: пробуем ответить по FAQ, иначе передаём вопрос администратору."""
    if not message.text:
        return
    answer = answer_faq(message.text)
    if answer:
        await message.answer(answer)
        return

    client_id = booking_service.upsert_client(db_conn, telegram_id=message.from_user.id)
    booking_service.log_handoff(db_conn, client_id, message.text)
    await message.answer(
        "Пока не знаю ответа на этот вопрос — передала администратору, скоро ответят лично."
    )
