from telegram import InlineKeyboardButton, InlineKeyboardMarkup

def get_cancel_keyboard():
    """Кнопка отмены для сессии отправки."""
    button = InlineKeyboardButton("❌ Отменить отправку", callback_data="cancel_send")
    return InlineKeyboardMarkup([[button]])

def get_show_sender_keyboard(receiver_message_id):
    """Кнопка для админа: показать отправителя."""
    button = InlineKeyboardButton(
        "👤 Показать отправителя",
        callback_data=f"show_sender_{receiver_message_id}"
    )
    return InlineKeyboardMarkup([[button]])