from aiogram import Router, F
from aiogram.types import CallbackQuery
from database import get_user_by_telegram_id
from utils.localization import text
from keyboards.main_menu import main_menu

router = Router()

@router.callback_query(F.data == "main_menu")
async def back_to_main_menu(callback: CallbackQuery):
    user = await get_user_by_telegram_id(callback.from_user.id)
    await callback.message.edit_text(
        text("main_menu", user.language),
        reply_markup=main_menu(user.language)
    )
    await callback.answer()

@router.callback_query(F.data == "my_profile")
async def show_profile_menu(callback: CallbackQuery):
    from handlers.profile import show_profile
    await show_profile(callback)

@router.callback_query(F.data == "rate_people")
async def start_rating(callback: CallbackQuery):
    from handlers.rating import show_next_profile
    await show_next_profile(callback)

@router.callback_query(F.data == "who_rated_me")
async def show_who_rated_me(callback: CallbackQuery):
    from handlers.who_rated_me import show_who_rated_me
    await show_who_rated_me(callback)