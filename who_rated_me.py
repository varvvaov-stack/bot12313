from aiogram import Router, F
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from database import get_user_by_telegram_id, get_votes_for_user, get_user_by_db_id
from utils.localization import text
from utils.helpers import format_profile_text
from handlers.menu import back_to_main_menu

router = Router()
current_rated_index = {}  # храним текущий индекс для каждого пользователя

async def show_who_rated_me(callback: CallbackQuery):
    user = await get_user_by_telegram_id(callback.from_user.id)
    votes = await get_votes_for_user(user.id)
    if not votes:
        await callback.message.edit_text(
            text("no_one_rated", user.language),
            reply_markup=back_to_main_menu(user.language)
        )
        return
    current_rated_index[user.id] = 0
    await show_rated_profile(callback, user.id, 0)

async def show_rated_profile(callback: CallbackQuery, user_id: int, index: int):
    votes = await get_votes_for_user(user_id)
    if index >= len(votes):
        await callback.message.edit_text(
            text("end_of_list", user.language),
            reply_markup=back_to_main_menu(user.language)
        )
        return
    rater, rating = votes[index]
    caption = format_profile_text(rater, user.language)
    caption += f"\n\n⭐️ Оценка: {rating}"
    # если оценка >=8, показываем кнопку "Написать сообщение"
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=text("prev", user.language), callback_data="rated_prev"),
         InlineKeyboardButton(text=text("next", user.language), callback_data="rated_next")],
        [InlineKeyboardButton(text=text("back", user.language), callback_data="main_menu")]
    ])
    if rating >= 8:
        keyboard.inline_keyboard.insert(0, [InlineKeyboardButton(text=text("send_message", user.language), callback_data=f"send_msg_{rater.id}")])
    await callback.message.edit_caption(
        caption=caption,
        reply_markup=keyboard
    )
    await callback.answer()

@router.callback_query(F.data == "rated_prev")
async def rated_prev(callback: CallbackQuery):
    user = await get_user_by_telegram_id(callback.from_user.id)
    idx = current_rated_index.get(user.id, 0)
    if idx > 0:
        current_rated_index[user.id] = idx - 1
        await show_rated_profile(callback, user.id, idx - 1)
    else:
        await callback.answer(text("first_profile", user.language))

@router.callback_query(F.data == "rated_next")
async def rated_next(callback: CallbackQuery):
    user = await get_user_by_telegram_id(callback.from_user.id)
    idx = current_rated_index.get(user.id, 0)
    votes = await get_votes_for_user(user.id)
    if idx + 1 < len(votes):
        current_rated_index[user.id] = idx + 1
        await show_rated_profile(callback, user.id, idx + 1)
    else:
        await callback.answer(text("last_profile", user.language))

async def notify_high_rating(target_user, rater, rating):
    # target_user - объект User, rater - объект User
    await bot.send_message(
        target_user.telegram_id,
        text("high_rating_notification", target_user.language).format(rating=rating),
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=text("view", target_user.language), callback_data="who_rated_me")]
        ])
    )