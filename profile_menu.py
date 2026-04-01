def profile_menu(lang):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=text("edit_photo", lang), callback_data="edit_photo")],
        [InlineKeyboardButton(text=text("select_gender", lang), callback_data="select_gender")],
        [InlineKeyboardButton(text=text("edit_city", lang), callback_data="edit_city")],
        [InlineKeyboardButton(text=text("edit_age", lang), callback_data="edit_age")],
        [InlineKeyboardButton(text=text("edit_description", lang), callback_data="edit_description")],
        [InlineKeyboardButton(text=text("next", lang), callback_data="profile_next")],
        [InlineKeyboardButton(text=text("back", lang), callback_data="main_menu")]
    ])

def profile_menu_page2(lang):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=text("disable_profile", lang), callback_data="disable_profile")],
        [InlineKeyboardButton(text=text("change_language", lang), callback_data="change_language")],
        [InlineKeyboardButton(text=text("verify_profile", lang), callback_data="verify_profile")],
        [InlineKeyboardButton(text=text("back", lang), callback_data="profile_back_to_main")]
    ])