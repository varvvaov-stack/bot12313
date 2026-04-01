def rating_keyboard(target_id: int, lang: str):
    buttons = []
    for i in range(1, 11):
        buttons.append(InlineKeyboardButton(text=str(i), callback_data=f"rate_{target_id}_{i}"))
    return InlineKeyboardMarkup(inline_keyboard=[buttons[i:i+5] for i in range(0,10,5)] + [
        [InlineKeyboardButton(text=text("complaint", lang), callback_data=f"complaint_{target_id}")],
        [InlineKeyboardButton(text=text("back", lang), callback_data="main_menu")]
    ])

def repeat_round_keyboard(lang):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=text("yes", lang), callback_data="repeat_round_yes"),
         InlineKeyboardButton(text=text("no", lang), callback_data="repeat_round_no")]
    ])