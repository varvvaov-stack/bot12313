from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandStart
from database import get_user_by_telegram_id, create_user
from utils.localization import text
from keyboards.main_menu import main_menu, registration_ready_keyboard
from handlers.registration import start_registration

router = Router()

@router.message(CommandStart())
async def cmd_start(message: Message):
    user = await get_user_by_telegram_id(message.from_user.id)
    if not user:
        # новый пользователь
        user = await create_user(
            telegram_id=message.from_user.id,
            username=message.from_user.username,
            full_name=message.from_user.full_name,
            language='ru'
        )
        await message.answer(
            text("registration_welcome", user.language),
            reply_markup=registration_ready_keyboard(user.language)
        )
        return

    # пользователь уже есть
    if user.moderation_status == 'pending':
        await message.answer(
            text("registration_pending", user.language)
        )
        return
    elif user.moderation_status == 'rejected':
        await message.answer(
            text("registration_rejected", user.language),
            reply_markup=registration_ready_keyboard(user.language)
        )
        return
    elif user.moderation_status == 'approved' and user.is_active:
        await message.answer(
            text("main_menu", user.language),
            reply_markup=main_menu(user.language)
        )
    else:
        # заблокирован или отключён
        await message.answer(text("account_disabled", user.language))