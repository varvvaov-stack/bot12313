from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from database import get_user_by_db_id, save_message, get_user_by_telegram_id
from utils.localization import text
from keyboards.common import back_keyboard

router = Router()

class MessageState(StatesGroup):
    waiting_text = State()

@router.callback_query(F.data.startswith("send_msg_"))
async def start_send_message(callback: CallbackQuery, state: FSMContext):
    target_id = int(callback.data.split('_')[2])
    target_user = await get_user_by_db_id(target_id)
    sender = await get_user_by_telegram_id(callback.from_user.id)
    await callback.message.edit_caption(
        caption=text("send_message_prompt", sender.language).format(name=target_user.name),
        reply_markup=back_keyboard(sender.language)
    )
    await state.update_data(target_id=target_id)
    await state.set_state(MessageState.waiting_text)
    await callback.answer()

@router.message(MessageState.waiting_text)
async def process_message_text(message: Message, state: FSMContext):
    data = await state.get_data()
    target_id = data['target_id']
    sender = await get_user_by_telegram_id(message.from_user.id)
    target_user = await get_user_by_db_id(target_id)
    # сохраняем сообщение
    await save_message(sender.id, target_id, message.text)
    # отправляем получателю
    await message.bot.send_message(
        target_user.telegram_id,
        text("new_message_notification", target_user.language).format(text=message.text),
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=text("reply", target_user.language), callback_data=f"reply_{sender.id}")]
        ])
    )
    await message.answer(text("message_sent", sender.language))
    await state.clear()
    # вернуться в главное меню
    from handlers.menu import back_to_main_menu
    await back_to_main_menu(message)