from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, ForeignKey, Text, BigInteger
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()

class User(Base):
    __tablename__ = 'users'
    id = Column(Integer, primary_key=True)
    telegram_id = Column(BigInteger, unique=True, nullable=False)
    username = Column(String)
    full_name = Column(String)
    language = Column(String, default='ru')
    is_admin = Column(Boolean, default=False)
    is_active = Column(Boolean, default=False)      # анкета активна (прошла модерацию)
    is_blocked = Column(Boolean, default=False)     # заблокирован админом
    is_verified = Column(Boolean, default=False)    # прошёл верификацию видео
    moderation_status = Column(String, default='pending')  # pending, approved, rejected

    # Профиль
    photo_file_id = Column(String)
    name = Column(String)
    age = Column(Integer)
    city = Column(String)
    description = Column(Text)
    gender = Column(String)          # male / female
    want_gender = Column(String)     # male / female / both

    registration_date = Column(DateTime, default=datetime.utcnow)
    last_rate_time = Column(DateTime)   # для антифлуда
    rate_count_last_hour = Column(Integer, default=0)

    # Рейтинг
    sum_ratings = Column(Integer, default=0)
    votes_count = Column(Integer, default=0)
    avg_rating = Column(Float, default=0.0)

    # Счётчик оценок для удаления стикера 🆕 (новый профиль)
    ratings_given_to_remove_new = Column(Integer, default=0)  # сколько анкет оценил

class Vote(Base):
    __tablename__ = 'votes'
    voter_id = Column(Integer, ForeignKey('users.id'), primary_key=True)
    target_id = Column(Integer, ForeignKey('users.id'), primary_key=True)
    rating = Column(Integer, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class Complaint(Base):
    __tablename__ = 'complaints'
    id = Column(Integer, primary_key=True)
    complainant_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    target_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    reason = Column(String, nullable=False)
    status = Column(String, default='pending')  # pending, resolved, rejected
    created_at = Column(DateTime, default=datetime.utcnow)
    reviewed_by = Column(Integer)
    reviewed_at = Column(DateTime)

class MessageLog(Base):
    __tablename__ = 'message_log'
    id = Column(Integer, primary_key=True)
    from_user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    to_user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    text = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class RateLimit(Base):
    __tablename__ = 'rate_limit'
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    hour_start = Column(DateTime, nullable=False)
    count = Column(Integer, default=0)

class VerificationCode(Base):
    __tablename__ = 'verification_codes'
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    code = Column(String(3), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    used = Column(Boolean, default=False)