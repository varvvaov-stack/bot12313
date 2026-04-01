from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from utils.localization import text

def main_menu(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=text("my_profile", lang), callback_data="my_profile")],
        [InlineKeyboardButton(text=text("rate_people", lang), callback_data="rate_people")],
        [InlineKeyboardButton(text=text("who_rated_me", lang), callback_data="who_rated_me")]
    ])

def registration_ready_keyboard(lang):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=text("ready", lang), callback_data="start_registration")]
    ])