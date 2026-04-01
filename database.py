from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import select, and_, func, update
from config import DATABASE_URL
from models import Base, User, Vote, Complaint, MessageLog, RateLimit, VerificationCode
from datetime import datetime, timedelta
import random
import asyncio

engine = create_async_engine(
    DATABASE_URL.replace('sqlite:///', 'sqlite+aiosqlite:///'),
    echo=False
)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

# --- Пользователи ---
async def get_user_by_telegram_id(telegram_id: int):
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(User).where(User.telegram_id == telegram_id))
        return result.scalar_one_or_none()

async def get_user_by_db_id(user_id: int):
    async with AsyncSessionLocal() as session:
        return await session.get(User, user_id)

async def create_user(telegram_id: int, username: str, full_name: str, language: str = 'ru'):
    async with AsyncSessionLocal() as session:
        user = User(
            telegram_id=telegram_id,
            username=username,
            full_name=full_name,
            language=language,
            moderation_status='pending'
        )
        session.add(user)
        await session.commit()
        return user

async def update_user(user: User, **kwargs):
    async with AsyncSessionLocal() as session:
        for key, value in kwargs.items():
            setattr(user, key, value)
        await session.commit()

async def get_pending_approval_users():
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(User).where(
                User.moderation_status == 'pending',
                User.name.isnot(None),
                User.photo_file_id.isnot(None)
            )
        )
        return result.scalars().all()

async def get_all_users():
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(User))
        return result.scalars().all()

# --- Голоса ---
async def has_voted(voter_id: int, target_id: int) -> bool:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Vote).where(Vote.voter_id == voter_id, Vote.target_id == target_id)
        )
        return result.scalar_one_or_none() is not None

async def save_vote(voter_id: int, target_id: int, rating: int):
    async with AsyncSessionLocal() as session:
        vote = Vote(voter_id=voter_id, target_id=target_id, rating=rating)
        session.add(vote)

        # обновляем рейтинг цели
        target = await session.get(User, target_id)
        target.sum_ratings += rating
        target.votes_count += 1
        target.avg_rating = target.sum_ratings / target.votes_count

        # увеличиваем счётчик оценок для удаления стикера 🆕 у голосующего
        voter = await session.get(User, voter_id)
        voter.ratings_given_to_remove_new += 1
        # если достиг 15, то убираем 🆕 (в helpers будет проверка)

        # Записываем лимит
        now = datetime.utcnow()
        hour_start = now.replace(minute=0, second=0, microsecond=0)
        limit_entry = await session.execute(
            select(RateLimit).where(
                RateLimit.user_id == voter_id,
                RateLimit.hour_start == hour_start
            )
        )
        limit = limit_entry.scalar_one_or_none()
        if limit:
            limit.count += 1
        else:
            limit = RateLimit(user_id=voter_id, hour_start=hour_start, count=1)
            session.add(limit)

        await session.commit()

async def get_rate_count_last_hour(user_id: int) -> int:
    now = datetime.utcnow()
    hour_start = now.replace(minute=0, second=0, microsecond=0)
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(RateLimit).where(
                RateLimit.user_id == user_id,
                RateLimit.hour_start == hour_start
            )
        )
        limit = result.scalar_one_or_none()
        return limit.count if limit else 0

async def get_random_unrated_user(voter_id: int, want_gender: str = None):
    async with AsyncSessionLocal() as session:
        # строим запрос: активные, не заблокированные, одобренные анкеты, не голосовал
        query = select(User).where(
            User.is_active == True,
            User.is_blocked == False,
            User.moderation_status == 'approved',
            User.id != voter_id,
            ~User.id.in_(select(Vote.target_id).where(Vote.voter_id == voter_id))
        )
        if want_gender and want_gender != 'both':
            query = query.where(User.gender == want_gender)

        # исключаем анкеты, отключённые пользователем (is_active=false уже)
        result = await session.execute(query)
        users = result.scalars().all()
        if not users:
            return None
        return random.choice(users)

# --- Жалобы ---
async def create_complaint(complainant_id: int, target_id: int, reason: str):
    async with AsyncSessionLocal() as session:
        complaint = Complaint(complainant_id=complainant_id, target_id=target_id, reason=reason)
        session.add(complaint)
        await session.commit()
        return complaint

async def get_pending_complaints():
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Complaint).where(Complaint.status == 'pending')
        )
        return result.scalars().all()

async def resolve_complaint(complaint_id: int, status: str, admin_id: int):
    async with AsyncSessionLocal() as session:
        complaint = await session.get(Complaint, complaint_id)
        complaint.status = status
        complaint.reviewed_by = admin_id
        complaint.reviewed_at = datetime.utcnow()
        await session.commit()

async def block_user(user_id: int):
    async with AsyncSessionLocal() as session:
        user = await session.get(User, user_id)
        if user:
            user.is_blocked = True
            user.is_active = False
            await session.commit()

async def unblock_user(user_id: int):
    async with AsyncSessionLocal() as session:
        user = await session.get(User, user_id)
        if user:
            user.is_blocked = False
            user.is_active = True
            await session.commit()

# --- Сообщения ---
async def save_message(from_user_id: int, to_user_id: int, text: str):
    async with AsyncSessionLocal() as session:
        msg = MessageLog(from_user_id=from_user_id, to_user_id=to_user_id, text=text)
        session.add(msg)
        await session.commit()

async def get_messages_between(user_id1: int, user_id2: int):
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(MessageLog).where(
                (MessageLog.from_user_id == user_id1) & (MessageLog.to_user_id == user_id2) |
                (MessageLog.from_user_id == user_id2) & (MessageLog.to_user_id == user_id1)
            ).order_by(MessageLog.created_at)
        )
        return result.scalars().all()

# --- Статистика ---
async def get_stats():
    async with AsyncSessionLocal() as session:
        total_users = await session.execute(select(func.count()).select_from(User))
        total_approved = await session.execute(select(func.count()).where(User.moderation_status == 'approved'))
        total_male = await session.execute(select(func.count()).where(User.gender == 'male'))
        total_female = await session.execute(select(func.count()).where(User.gender == 'female'))
        return {
            'total': total_users.scalar(),
            'approved': total_approved.scalar(),
            'male': total_male.scalar(),
            'female': total_female.scalar()
        }

# --- Верификация ---
async def create_verification_code(user_id: int) -> str:
    code = str(random.randint(100, 999))
    async with AsyncSessionLocal() as session:
        # удаляем старые неиспользованные
        await session.execute(
            delete(VerificationCode).where(VerificationCode.user_id == user_id, VerificationCode.used == False)
        )
        vc = VerificationCode(user_id=user_id, code=code)
        session.add(vc)
        await session.commit()
        return code

async def verify_code(user_id: int, code: str) -> bool:
    async with AsyncSessionLocal() as session:
        vc = await session.execute(
            select(VerificationCode).where(
                VerificationCode.user_id == user_id,
                VerificationCode.code == code,
                VerificationCode.used == False
            )
        )
        vc = vc.scalar_one_or_none()
        if vc:
            vc.used = True
            await session.commit()
            return True
        return False

# --- Доп. helpers ---
async def get_votes_for_user(target_id: int):
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Vote.rating, User).join(User, Vote.voter_id == User.id).where(Vote.target_id == target_id)
        )
        return [(row[1], row[0]) for row in result.all()]  # (user, rating)

async def user_has_new_sticker(user: User) -> bool:
    # 🆕 показывать, если пользователь недавно зарегистрирован (<24 часа) ИЛИ оценил <15 анкет
    if (datetime.utcnow() - user.registration_date).total_seconds() < 86400:
        return True
    return user.ratings_given_to_remove_new < 15