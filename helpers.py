from database import user_has_new_sticker

def format_profile_text(user, lang):
    # возвращает текст анкеты
    gender_text = "Мужской" if user.gender == "male" else "Женский" if user.gender == "female" else "Не указан"
    want_text = "Мужчин" if user.want_gender == "male" else "Женщин" if user.want_gender == "female" else "Всех"
    if lang == 'ru':
        return (f"👤 {user.name}, {user.age} лет\n"
                f"📍 {user.city}\n"
                f"📝 {user.description or ''}\n"
                f"🎭 Пол: {gender_text}\n"
                f"🔍 Ищет: {want_text}")
    else:
        # английская версия
        return (f"👤 {user.name}, {user.age} y.o.\n"
                f"📍 {user.city}\n"
                f"📝 {user.description or ''}\n"
                f"🎭 Gender: {user.gender}\n"
                f"🔍 Looking for: {user.want_gender}")