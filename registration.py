from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from database import get_user_by_telegram_id, update_user
from utils.localization import text
from keyboards.common import back_keyboard

router = Router()

class RegStates(StatesGroup):
    waiting_name = State()
    waiting_photo = State()
    waiting_city = State()
    waiting_description = State()
    waiting_gender = State()
    waiting_want_gender = State()

@router.callback_query(F.data == "start_registration")
async def start_registration(callback: CallbackQuery, state: FSMContext):
    user = await get_user_by_telegram_id(callback.from_user.id)
    await callback.message.answer(text("reg_ask_name", user.language), reply_markup=back_keyboard(user.language))
    await state.set_state(RegStates.waiting_name)
    await callback.answer()

@router.message(RegStates.waiting_name)
async def process_name(message: Message, state: FSMContext):
    user = await get_user_by_telegram_id(message.from_user.id)
    await update_user(user, name=message.text)
    await message.answer(text("reg_ask_photo", user.language), reply_markup=back_keyboard(user.language))
    await state.set_state(RegStates.waiting_photo)

@router.message(RegStates.waiting_photo, F.photo)
async def process_photo(message: Message, state: FSMContext):
    user = await get_user_by_telegram_id(message.from_user.id)
    photo_file_id = message.photo[-1].file_id
    await update_user(user, photo_file_id=photo_file_id)
    await message.answer(text("reg_ask_city", user.language), reply_markup=back_keyboard(user.language))
    await state.set_state(RegStates.waiting_city)

@router.message(RegStates.waiting_city)
async def process_city(message: Message, state: FSMContext):
    user = await get_user_by_telegram_id(message.from_user.id)
    await update_user(user, city=message.text)
    await message.answer(text("reg_ask_description", user.language), reply_markup=back_keyboard(user.language))
    await state.set_state(RegStates.waiting_description)

@router.message(RegStates.waiting_description)
async def process_description(message: Message, state: FSMContext):
    user = await get_user_by_telegram_id(message.from_user.id)
    await update_user(user, description=message.text)
    await message.answer(text("reg_ask_gender", user.language), reply_markup=gender_keyboard(user.language))
    await state.set_state(RegStates.waiting_gender)

@router.callback_query(RegStates.waiting_gender, F.data.in_({"gender_male", "gender_female"}))
async def process_gender(callback: CallbackQuery, state: FSMContext):
    user = await get_user_by_telegram_id(callback.from_user.id)
    gender = "male" if callback.data == "gender_male" else "female"
    await update_user(user, gender=gender)
    await callback.message.edit_text(text("reg_ask_want_gender", user.language), reply_markup=want_gender_keyboard(user.language))
    await state.set_state(RegStates.waiting_want_gender)
    await callback.answer()

@router.callback_query(RegStates.waiting_want_gender, F.data.in_({"want_male", "want_female", "want_both"}))
async def process_want_gender(callback: CallbackQuery, state: FSMContext):
    user = await get_user_by_telegram_id(callback.from_user.id)
    mapping = {"want_male": "male", "want_female": "female", "want_both": "both"}
    want_gender = mapping[callback.data]
    await update_user(user, want_gender=want_gender)
    # анкета заполнена, отправляем на модерацию
    await callback.message.edit_text(text("reg_submitted", user.language))
    await state.clear()
    # уведомляем админов
    from handlers.admin import notify_admin_new_profile
    await notify_admin_new_profile(user)
    await callback.answer()

def gender_keyboard(lang):
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=text("male", lang), callback_data="gender_male")],
        [InlineKeyboardButton(text=text("female", lang), callback_data="gender_female")],
        [InlineKeyboardButton(text=text("back", lang), callback_data="reg_back")]
    ])

def want_gender_keyboard(lang):
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=text("want_male", lang), callback_data="want_male")],
        [InlineKeyboardButton(text=text("want_female", lang), callback_data="want_female")],
        [InlineKeyboardButton(text=text("want_both", lang), callback_data="want_both")],
        [InlineKeyboardButton(text=text("back", lang), callback_data="reg_back")]
    ])

@router.callback_query(F.data == "reg_back")
async def reg_back(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await start_registration(callback, state)