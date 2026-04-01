from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from database import get_user_by_telegram_id, get_random_unrated_user, save_vote, get_rate_count_last_hour, has_voted
from config import RATE_LIMIT_PER_HOUR_UNVERIFIED, RATE_LIMIT_PER_HOUR_VERIFIED
from utils.localization import text
from utils.helpers import format_profile_text, user_has_new_sticker
from keyboards.rating_menu import rating_keyboard, repeat_round_keyboard
from handlers.menu import back_to_main_menu
import time

router = Router()
last_rate_time = {}  # для антифлуда (можно хранить в БД)

@router.callback_query(F.data == "rate_people")
async def show_next_profile(callback: CallbackQuery):
    user = await get_user_by_telegram_id(callback.from_user.id)
    # проверка лимита оценок за час
    count = await get_rate_count_last_hour(user.id)
    limit = RATE_LIMIT_PER_HOUR_VERIFIED if user.is_verified else RATE_LIMIT_PER_HOUR_UNVERIFIED
    if count >= limit:
        await callback.message.edit_text(
            text("rate_limit_exceeded", user.language).format(limit=limit),
            reply_markup=back_to_main_menu(user.language)
        )
        await callback.answer()
        return

    # антифлуд: если пользователь быстро нажимает (менее 1 сек между оценками)
    now = time.time()
    if user.id in last_rate_time and now - last_rate_time[user.id] < 1:
        await callback.message.edit_text(
            text("too_fast", user.language),
            reply_markup=back_to_main_menu(user.language)
        )
        await callback.answer()
        return
    last_rate_time[user.id] = now

    target = await get_random_unrated_user(user.id, user.want_gender)
    if not target:
        # все анкеты просмотрены
        await callback.message.edit_text(
            text("all_rated", user.language),
            reply_markup=repeat_round_keyboard(user.language)
        )
        await callback.answer()
        return

    # формируем текст анкеты
    caption = format_profile_text(target, user.language)
    if user_has_new_sticker(target):
        caption = "🆕 " + caption
    if target.is_verified:
        caption = "✅ " + caption

    await callback.message.edit_caption(
        caption=caption,
        reply_markup=rating_keyboard(target.id, user.language)
    )
    await callback.answer()

@router.callback_query(F.data.startswith("rate_"))
async def process_rating(callback: CallbackQuery):
    _, target_id_str, rating_str = callback.data.split('_')
    target_id = int(target_id_str)
    rating = int(rating_str)
    voter = await get_user_by_telegram_id(callback.from_user.id)

    # проверка на повторный голос
    if await has_voted(voter.id, target_id):
        await callback.answer(text("already_voted", voter.language), show_alert=True)
        return

    # проверка лимита (ещё раз)
    count = await get_rate_count_last_hour(voter.id)
    limit = RATE_LIMIT_PER_HOUR_VERIFIED if voter.is_verified else RATE_LIMIT_PER_HOUR_UNVERIFIED
    if count >= limit:
        await callback.answer(text("rate_limit_exceeded_short", voter.language), show_alert=True)
        return

    await save_vote(voter.id, target_id, rating)

    # уведомление цели, если оценка >=8
    if rating >= 8:
        target_user = await get_user_by_db_id(target_id)
        if target_user:
            from handlers.who_rated_me import notify_high_rating
            await notify_high_rating(target_user, voter, rating)

    await callback.answer(text("rating_saved", voter.language))
    # переходим к следующей анкете
    await show_next_profile(callback)

@router.callback_query(F.data == "repeat_round_yes")
async def repeat_round(callback: CallbackQuery):
    # сбрасываем историю оценок (удаляем из votes? нет, просто заново показываем)
    # технически, можно просто вызвать show_next_profile, но нужно исключить ранее оценённых.
    # В текущей реализации get_random_unrated_user уже исключает оценённых.
    # Чтобы начать новый круг, нужно сбросить для этого пользователя список просмотренных?
    # Для простоты: если повторяем круг, то просто заново выдаём тех же пользователей,
    # но они уже оценены, поэтому новых не будет. Нужно сбросить голоса?
    # По ТЗ: "хотите повторить круг?" – значит, заново показываются все анкеты (сброс истории оценок).
    # Реализуем функцию reset_votes_for_user, удаляющую все голоса этого пользователя.
    from database import reset_votes_for_user
    voter = await get_user_by_telegram_id(callback.from_user.id)
    await reset_votes_for_user(voter.id)
    await show_next_profile(callback)
    await callback.answer()

@router.callback_query(F.data == "repeat_round_no")
async def cancel_repeat(callback: CallbackQuery):
    await back_to_main_menu(callback)