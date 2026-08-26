from aiogram import Dispatcher

from .booking import router as booking_router
from .faq_handler import router as faq_router
from .my_bookings import router as my_bookings_router
from .start import router as start_router


def register_handlers(dp: Dispatcher) -> None:
    # Порядок важен: faq_router — catch-all, регистрируется последним.
    dp.include_router(start_router)
    dp.include_router(booking_router)
    dp.include_router(my_bookings_router)
    dp.include_router(faq_router)
