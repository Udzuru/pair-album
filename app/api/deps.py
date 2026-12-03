import uuid

from fastapi import Depends, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import verify_token
from app.db.models import User
from app.db.session import get_db


async def current_user(
    authorization: str | None = Header(None),
    db: AsyncSession = Depends(get_db),
) -> User:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Требуется авторизация")
    subject = verify_token(authorization[7:])
    if not subject:
        raise HTTPException(401, "Сессия истекла, войдите заново")
    try:
        user_id = uuid.UUID(subject)
    except ValueError:
        raise HTTPException(401, "Невалидный токен")
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise HTTPException(401, "Пользователь не найден")
    return user
