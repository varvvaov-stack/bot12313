from aiogram import Router, F
from aiogram.types import CallbackQuery
from database import get_user_by_telegram_id, get_user_by_db_id, create_complaint
from utils.localization import text
from keyboards.complaints import complaint_reasons_keyboard

router = Router()

@router.callback_query(F.data.startswith("complaint_"))
async def start_complaint(callback: CallbackQuery):
    target_id = int(callback.data.split('_')[1])
    user = await get_user_by_telegram_id(callback.from_user.id)
    await callback.message.edit_caption(
        caption=text("choose_complaint_reason", user.language),
        reply_markup=complaint_reasons_keyboard(target_id, user.language)
    )
    await callback.answer()

@router.callback_query(F.data.startswith("complaint_reason_"))
async def process_complaint(callback: CallbackQuery):
    _, reason, target_id_str = callback.data.split('_')
    target_id = int(target_id_str)
    complainant = await get_user_by_telegram_id(callback.from_user.id)
    target = await get_user_by_db_id(target_id)
    await create_complaint(complainant.id, target.id, reason)
    await callback.message.edit_caption(
        caption=text("complaint_submitted", complainant.language),
        reply_markup=back_to_main_menu(complainant.language)
    )
    # уведомить админов
    from handlers.admin import notify_admin_complaint
    await notify_admin_complaint(complainant, target, reason)
    await callback.answer()