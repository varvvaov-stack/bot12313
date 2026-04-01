from aiogram import Router, F, Bot
from aiogram.types import CallbackQuery, Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from database import get_user_by_telegram_id, get_pending_approval_users, update_user, get_stats, get_all_users, get_pending_complaints, resolve_complaint, block_user, unblock_user, get_user_by_db_id
from config import ADMIN_IDS, ADMIN_CHAT_ID
from utils.localization import text
from utils.helpers import format_profile_text
from keyboards.admin_menu import admin_menu, admin_complaint_keyboard, admin_approve_keyboard, admin_back_keyboard

router = Router()
bot = Bot.get_current()  # надо передавать bot в функции, но для краткости будем использовать текущий

class AdminBroadcast(StatesGroup):
    waiting_text = State()

class AdminUnblock(StatesGroup):
    waiting_user_id = State()

class AdminFind(StatesGroup):
    waiting_user_id = State()

class AdminGrant(StatesGroup):
    waiting_user_id = State()

@router.message(lambda msg: msg.from_user.id in ADMIN_IDS and msg.text == '/admin')
async def admin_panel(message: Message):
    await message.answer("Админ-панель", reply_markup=admin_menu())

# --- Принять анкету ---
@router.callback_query(F.data == "admin_approve_profiles")
async def list_pending_profiles(callback: CallbackQuery):
    pending = await get_pending_approval_users()
    if not pending:
        await callback.message.edit_text("Нет анкет на модерацию.", reply_markup=admin_back_keyboard())
        return
    # показываем первую
    current = pending[0]
    caption = format_profile_text(current, 'ru')
    await callback.message.edit_caption(
        caption=caption,
        reply_markup=admin_approve_keyboard(current.id)
    )

@router.callback_query(F.data.startswith("approve_"))
async def approve_profile(callback: CallbackQuery):
    user_id = int(callback.data.split('_')[1])
    user = await get_user_by_db_id(user_id)
    await update_user(user, moderation_status='approved', is_active=True)
    await bot.send_message(
        user.telegram_id,
        text("profile_approved", user.language),
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=text("start", user.language), callback_data="start")]
        ])
    )
    await callback.message.edit_text("Анкета одобрена.", reply_markup=admin_menu())
    await callback.answer()

@router.callback_query(F.data.startswith("reject_"))
async def reject_profile(callback: CallbackQuery):
    user_id = int(callback.data.split('_')[1])
    user = await get_user_by_db_id(user_id)
    await update_user(user, moderation_status='rejected')
    await bot.send_message(
        user.telegram_id,
        text("profile_rejected", user.language)
    )
    await callback.message.edit_text("Анкета отклонена.", reply_markup=admin_menu())
    await callback.answer()

# --- Статистика ---
@router.callback_query(F.data == "admin_stats")
async def show_stats(callback: CallbackQuery):
    stats = await get_stats()
    text = f"📊 Статистика:\nВсего пользователей: {stats['total']}\nАктивных анкет: {stats['approved']}\nМужских: {stats['male']}\nЖенских: {stats['female']}"
    await callback.message.edit_text(text, reply_markup=admin_back_keyboard())
    await callback.answer()

# --- Рассылка ---
@router.callback_query(F.data == "admin_broadcast")
async def start_broadcast(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text("Введите текст для рассылки:")
    await state.set_state(AdminBroadcast.waiting_text)
    await callback.answer()

@router.message(AdminBroadcast.waiting_text)
async def broadcast_text(message: Message, state: FSMContext):
    text = message.text
    users = await get_all_users()
    count = 0
    for user in users:
        try:
            await bot.send_message(user.telegram_id, text)
            count += 1
        except:
            pass
    await message.answer(f"Рассылка завершена. Отправлено {count} пользователям.")
    await state.clear()

# --- Жалобы (ЖБ) ---
@router.callback_query(F.data == "admin_complaints")
async def list_complaints(callback: CallbackQuery):
    complaints = await get_pending_complaints()
    if not complaints:
        await callback.message.edit_text("Нет жалоб.", reply_markup=admin_back_keyboard())
        return
    # сохраняем список в data
    await callback.message.edit_text(
        "Жалоба #1",
        reply_markup=admin_complaint_keyboard(complaints[0].id)
    )
    # нужно хранить текущий индекс, для простоты сделаем через state
    # здесь опустим сложную навигацию

@router.callback_query(F.data.startswith("complaint_resolve_"))
async def resolve_complaint_action(callback: CallbackQuery):
    complaint_id = int(callback.data.split('_')[2])
    await resolve_complaint(complaint_id, 'resolved', callback.from_user.id)
    await callback.message.edit_text("Жалоба решена.", reply_markup=admin_menu())
    await callback.answer()

@router.callback_query(F.data.startswith("complaint_block_"))
async def block_from_complaint(callback: CallbackQuery):
    complaint_id = int(callback.data.split('_')[2])
    complaint = await get_complaint_by_id(complaint_id)  # нужно реализовать
    await block_user(complaint.target_id)
    await resolve_complaint(complaint_id, 'resolved', callback.from_user.id)
    await callback.message.edit_text("Пользователь заблокирован.", reply_markup=admin_menu())
    await callback.answer()

# --- Блокировка/разблокировка ---
@router.callback_query(F.data == "admin_block")
async def start_block(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text("Введите ID анкеты (айди в базе данных) для блокировки:")
    await state.set_state(AdminUnblock.waiting_user_id)
    await callback.answer()

@router.message(AdminUnblock.waiting_user_id)
async def block_by_id(message: Message, state: FSMContext):
    user_id = int(message.text)
    await block_user(user_id)
    await message.answer(f"Пользователь с ID {user_id} заблокирован.")
    await state.clear()

@router.callback_query(F.data == "admin_unblock")
async def start_unblock(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text("Введите ID анкеты для разблокировки:")
    await state.set_state(AdminUnblock.waiting_user_id)
    await callback.answer()

@router.message(AdminUnblock.waiting_user_id)
async def unblock_by_id(message: Message, state: FSMContext):
    user_id = int(message.text)
    await unblock_user(user_id)
    await message.answer(f"Пользователь с ID {user_id} разблокирован.")
    await state.clear()

# --- Поиск по ID ---
@router.callback_query(F.data == "admin_find")
async def start_find(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text("Введите ID анкеты:")
    await state.set_state(AdminFind.waiting_user_id)
    await callback.answer()

@router.message(AdminFind.waiting_user_id)
async def find_user(message: Message, state: FSMContext):
    user_id = int(message.text)
    user = await get_user_by_db_id(user_id)
    if not user:
        await message.answer("Пользователь не найден.")
        return
    caption = format_profile_text(user, 'ru')
    await message.answer_photo(photo=user.photo_file_id, caption=caption)
    await message.answer(f"Telegram ID: {user.telegram_id}\nUsername: @{user.username}")
    await state.clear()

# --- Выдать админа ---
@router.callback_query(F.data == "admin_grant")
async def start_grant(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text("Введите Telegram ID пользователя:")
    await state.set_state(AdminGrant.waiting_user_id)
    await callback.answer()

@router.message(AdminGrant.waiting_user_id)
async def grant_admin(message: Message, state: FSMContext):
    tg_id = int(message.text)
    user = await get_user_by_telegram_id(tg_id)
    if user:
        await update_user(user, is_admin=True)
        await message.answer(f"Пользователь {user.full_name} теперь администратор.")
    else:
        await message.answer("Пользователь не найден.")
    await state.clear()

# Вспомогательные функции для уведомлений
async def notify_admin_new_profile(user):
    caption = format_profile_text(user, 'ru')
    await bot.send_photo(
        ADMIN_CHAT_ID,
        photo=user.photo_file_id,
        caption=f"Новая анкета на модерацию:\n{caption}\nTelegram ID: {user.telegram_id}\nUsername: @{user.username}",
        reply_markup=admin_approve_keyboard(user.id)
    )