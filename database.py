import sqlite3
import secrets
import string
from config import logger

DB_NAME = 'anon_ask_bot.db'

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    # Таблица пользователей: chat_id, token, username, first_name
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (chat_id INTEGER PRIMARY KEY, token TEXT UNIQUE, 
                  username TEXT, first_name TEXT)''')
    # Таблица связей для ответов: receiver_message_id -> sender_chat_id, receiver_chat_id
    c.execute('''CREATE TABLE IF NOT EXISTS message_links
                 (receiver_message_id INTEGER PRIMARY KEY, 
                  sender_chat_id INTEGER, receiver_chat_id INTEGER)''')
    conn.commit()
    conn.close()
    logger.info("База данных инициализирована")

def generate_token(length=8):
    """Генерирует случайный токен из букв и цифр."""
    alphabet = string.ascii_lowercase + string.digits
    return ''.join(secrets.choice(alphabet) for _ in range(length))

def create_user(chat_id, username=None, first_name=None):
    """Создаёт нового пользователя с уникальным токеном."""
    token = generate_token()
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    try:
        c.execute('INSERT INTO users (chat_id, token, username, first_name) VALUES (?, ?, ?, ?)',
                  (chat_id, token, username, first_name))
        conn.commit()
        return token
    except sqlite3.IntegrityError:
        # Если пользователь уже есть, обновим данные и вернём существующий токен
        c.execute('SELECT token FROM users WHERE chat_id = ?', (chat_id,))
        row = c.fetchone()
        if row:
            token = row[0]
            # обновим имя/username
            c.execute('UPDATE users SET username = ?, first_name = ? WHERE chat_id = ?',
                      (username, first_name, chat_id))
            conn.commit()
            return token
        else:
            # пробуем ещё раз с новым токеном
            conn.close()
            return create_user(chat_id, username, first_name)
    finally:
        conn.close()

def get_user_by_token(token):
    """Возвращает chat_id пользователя по токену или None."""
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('SELECT chat_id FROM users WHERE token = ?', (token,))
    row = c.fetchone()
    conn.close()
    return row[0] if row else None

def get_token_by_user(chat_id):
    """Возвращает токен пользователя или None."""
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('SELECT token FROM users WHERE chat_id = ?', (chat_id,))
    row = c.fetchone()
    conn.close()
    return row[0] if row else None

def save_message_link(receiver_msg_id, sender_chat_id, receiver_chat_id):
    """Сохраняет связь для возможности ответа."""
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('INSERT OR REPLACE INTO message_links (receiver_message_id, sender_chat_id, receiver_chat_id) VALUES (?, ?, ?)',
              (receiver_msg_id, sender_chat_id, receiver_chat_id))
    conn.commit()
    conn.close()

def get_sender_by_message_id(message_id):
    """Возвращает (sender_chat_id, receiver_chat_id) или None."""
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('SELECT sender_chat_id, receiver_chat_id FROM message_links WHERE receiver_message_id = ?', (message_id,))
    row = c.fetchone()
    conn.close()
    return (row[0], row[1]) if row else None