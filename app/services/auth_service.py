import re

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password, make_token, verify_password
from app.db.models import User

USERNAME_RE = re.compile(r"^[a-z0-9_]{3,20}$")


async def register(db: AsyncSession, username: str, password: str) -> User | None:
    username = username.strip().lower()
    if not USERNAME_RE.match(username):
        return None
    existing = await db.execute(select(User).where(User.username == username))
    if existing.scalar_one_or_none():
        return None
    user = User(username=username, password_hash=hash_password(password))
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


async def authenticate(db: AsyncSession, username: str, password: str) -> User | None:
    result = await db.execute(select(User).where(User.username == username.strip().lower()))
    user = result.scalar_one_or_none()
    if not user or not user.password_hash or not user.is_active:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user


def issue_token(user: User) -> str:
    return make_token(str(user.id))
