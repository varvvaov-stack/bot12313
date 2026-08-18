from telegram import Update
from telegram.ext import ContextTypes
from config import ADMIN_IDS, logger
from database import (
    create_user, get_user_by_token, get_token_by_user,
    save_message_link, get_sender_by_message_id
)
from keyboards import get_cancel_keyboard, get_show_sender_keyboard


# --------------------- ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ---------------------

async def send_media_or_text(bot, chat_id, message, caption_prefix="", caption_suffix=""):
    if message.text:
        full_text = caption_prefix + message.text + caption_suffix
        return await bot.send_message(chat_id=chat_id, text=full_text)
    elif message.photo:
        caption = caption_prefix + (message.caption or "") + caption_suffix
        return await bot.send_photo(chat_id=chat_id, photo=message.photo[-1].file_id, caption=caption)
    elif message.video:
        caption = caption_prefix + (message.caption or "") + caption_suffix
        return await bot.send_video(chat_id=chat_id, video=message.video.file_id, caption=caption)
    elif message.audio:
        caption = caption_prefix + (message.caption or "") + caption_suffix
        return await bot.send_audio(chat_id=chat_id, audio=message.audio.file_id, caption=caption)
    elif message.voice:
        caption = caption_prefix + (message.caption or "") + caption_suffix
        return await bot.send_voice(chat_id=chat_id, voice=message.voice.file_id, caption=caption)
    elif message.video_note:
        return await bot.send_video_note(chat_id=chat_id, video_note=message.video_note.file_id)
    elif message.sticker:
        return await bot.send_sticker(chat_id=chat_id, sticker=message.sticker.file_id)
    elif message.document:
        caption = caption_prefix + (message.caption or "") + caption_suffix
        return await bot.send_document(chat_id=chat_id, document=message.document.file_id, caption=caption)
    else:
        return None


# --------------------- ОБРАБОТЧИКИ КОМАНД ---------------------

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    chat_id = update.effective_chat.id

    if context.args:
        token = context.args[0]
        receiver_chat_id = get_user_by_token(token)
        if receiver_chat_id:
            context.user_data['receiver_chat_id'] = receiver_chat_id
            context.user_data['sender_chat_id'] = chat_id
            await update.message.reply_text(
                "🚀 Здесь можно отправить анонимное сообщение человеку, который опубликовал эту ссылку.\n\n"
                "⚡️ Напишите сюда всё, что хотите ему передать, и через несколько секунд он получит ваше сообщение, но не будет знать от кого.\n\n"
                "Отправить можно: текст, фото, видео, стикеры, голосовые и видеосообщения (кружки).",
                reply_markup=get_cancel_keyboard()
            )
            return
        else:
            await update.message.reply_text("❌ Ссылка недействительна. Попросите пользователя создать новую ссылку.")
            return

    token = get_token_by_user(chat_id)
    if not token:
        token = create_user(chat_id, user.username, user.first_name)
    else:
        create_user(chat_id, user.username, user.first_name)

    bot_username = (await context.bot.get_me()).username
    link = f"https://t.me/{bot_username}?start={token}"

    message_text = (
        f"👋 <b>Привет, {user.first_name}!</b>\n\n"
        f"🚀 Начни получать <b>анонимные сообщения</b> прямо сейчас!\n\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"<b>🔗 Твоя ссылка:</b>\n"
        f"<code>{link}</code>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n\n"
        f"<i>☝️ Размести эту ссылку в описании профиля, чтобы начать получать анонимные сообщения 💬</i>"
    )
    await update.message.reply_text(message_text, parse_mode="HTML")


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Команды:\n"
        "/start – получить свою ссылку\n"
        "/help – эта справка\n"
        "/who <ID сообщения> – узнать отправителя (только для админа)\n\n"
        "Чтобы отправить анонимное сообщение, перейди по ссылке пользователя."
    )


async def who_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда для администратора: узнать отправителя по ID сообщения."""
    if update.effective_chat.id not in ADMIN_IDS:
        await update.message.reply_text("⛔ Только для администратора.")
        return
    if not context.args:
        await update.message.reply_text("Использование: /who ID_сообщения")
        return
    try:
        msg_id = int(context.args[0])
        link = get_sender_by_message_id(msg_id)
        if link:
            sender_chat_id, _ = link
            sender = await context.bot.get_chat(sender_chat_id)
            info = (
                f"👤 Отправитель:\n"
                f"ID: {sender.id}\n"
                f"Username: @{sender.username if sender.username else 'не указан'}\n"
                f"Имя: {sender.first_name} {sender.last_name or ''}"
            )
            await update.message.reply_text(info)
        else:
            await update.message.reply_text("❌ Сообщение с таким ID не найдено.")
    except ValueError:
        await update.message.reply_text("❌ ID должен быть числом.")


# --------------------- ОБРАБОТЧИК СООБЩЕНИЙ ОТ ОТПРАВИТЕЛЕЙ ---------------------

async def handle_sender_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    receiver_chat_id = context.user_data.get('receiver_chat_id')
    sender_chat_id = context.user_data.get('sender_chat_id')

    if not receiver_chat_id or sender_chat_id != chat_id:
        await update.message.reply_text(
            "Чтобы отправить анонимное сообщение, воспользуйтесь ссылкой пользователя.\n"
            "Получить свою ссылку можно командой /start"
        )
        return

    try:
        caption_prefix = "💬 У тебя новое анонимное сообщение!\n\n"
        caption_suffix = "\n\n⬅️ Свайпни для ответа."
        sent_msg = await send_media_or_text(
            bot=context.bot,
            chat_id=receiver_chat_id,
            message=update.message,
            caption_prefix=caption_prefix,
            caption_suffix=caption_suffix
        )
        if sent_msg is None:
            await update.message.reply_text("❌ Этот тип сообщений не поддерживается.")
            return

        save_message_link(sent_msg.message_id, sender_chat_id, receiver_chat_id)
        await update.message.reply_text("✅ Ваше сообщение отправлено анонимно!")
        await notify_admins(update, context, receiver_chat_id, sent_msg.message_id)
        context.user_data.clear()
    except Exception as e:
        logger.error(f"Ошибка при отправке сообщения: {e}")
        await update.message.reply_text("❌ Не удалось отправить сообщение. Попробуйте позже.")


async def notify_admins(update: Update, context: ContextTypes.DEFAULT_TYPE, receiver_chat_id, receiver_msg_id):
    user = update.effective_user
    sender_info = f"Отправитель: @{user.username if user.username else 'нет username'} (ID: {user.id})"
    try:
        receiver = await context.bot.get_chat(receiver_chat_id)
        receiver_info = f"Получатель: @{receiver.username if receiver.username else 'нет username'} (ID: {receiver.id})"
    except:
        receiver_info = f"Получатель: ID {receiver_chat_id}"

    admin_text = (
        f"📩 Новое анонимное сообщение!\n\n"
        f"{sender_info}\n"
        f"{receiver_info}\n"
        f"Тип: {update.message.effective_attachment.__class__.__name__ if update.message.effective_attachment else 'текст'}"
    )
    reply_markup = get_show_sender_keyboard(receiver_msg_id)
    for admin_id in ADMIN_IDS:
        try:
            await context.bot.send_message(
                chat_id=admin_id,
                text=admin_text,
                reply_markup=reply_markup
            )
        except Exception as e:
            logger.error(f"Не удалось отправить уведомление админу {admin_id}: {e}")


# --------------------- ОБРАБОТЧИК ОТВЕТОВ ПОЛУЧАТЕЛЯ ---------------------

async def handle_receiver_reply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message.reply_to_message:
        return

    replied_msg_id = update.message.reply_to_message.message_id
    link = get_sender_by_message_id(replied_msg_id)
    if not link:
        return

    sender_chat_id, receiver_chat_id = link

    try:
        await send_media_or_text(
            bot=context.bot,
            chat_id=sender_chat_id,
            message=update.message,
            caption_prefix="📨 Ответ на ваше анонимное сообщение:\n\n",
            caption_suffix=""
        )
        await update.message.reply_text("✅ Ваш ответ отправлен анонимно.")
    except Exception as e:
        logger.error(f"Ошибка при отправке ответа: {e}")
        await update.message.reply_text("❌ Не удалось отправить ответ.")


# --------------------- ОБРАБОТЧИКИ INLINE КНОПОК ---------------------

async def cancel_send_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    context.user_data.clear()
    await query.message.edit_text("❌ Отправка отменена.")
    await query.message.edit_reply_markup(reply_markup=None)


async def show_sender_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.from_user.id not in ADMIN_IDS:
        await query.message.reply_text("⛔ У вас нет прав для просмотра этой информации.")
        return

    data = query.data
    if not data.startswith("show_sender_"):
        return
    receiver_msg_id = int(data.split("_")[2])
    link = get_sender_by_message_id(receiver_msg_id)
    if not link:
        await query.message.reply_text("❌ Отправитель не найден.")
        return

    sender_chat_id, receiver_chat_id = link
    try:
        sender = await context.bot.get_chat(sender_chat_id)
        info = (
            f"👤 Информация об отправителе:\n"
            f"ID: {sender.id}\n"
            f"Username: @{sender.username if sender.username else 'не указан'}\n"
            f"Имя: {sender.first_name} {sender.last_name or ''}"
        )
        await query.message.reply_text(info)
    except Exception as e:
        logger.error(f"Ошибка получения данных отправителя: {e}")
        await query.message.reply_text("❌ Не удалось получить данные.")


# --------------------- ОБЩИЙ ОБРАБОТЧИК ДЛЯ ВСЕХ СООБЩЕНИЙ ---------------------

async def handle_all_messages(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.id in ADMIN_IDS:
        if update.message.reply_to_message:
            await handle_receiver_reply(update, context)
        return

    if 'receiver_chat_id' in context.user_data:
        await handle_sender_message(update, context)
        return

    if update.message.reply_to_message:
        await handle_receiver_reply(update, context)
        return

    await update.message.reply_text(
        "Чтобы отправить анонимное сообщение, воспользуйтесь ссылкой пользователя.\n"
        "Получить свою ссылку можно командой /start"
    )