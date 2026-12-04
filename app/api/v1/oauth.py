from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import make_token
from app.db.models import User
from app.db.session import get_db
from app.services.oauth_service import get_yandex_sso

router = APIRouter(prefix="/auth/oauth", tags=["oauth"])


@router.get("/yandex/login")
async def yandex_login():
    """Перенаправляет пользователя на страницу авторизации Яндекса."""
    sso = get_yandex_sso()
    async with sso:
        return await sso.get_login_redirect()


@router.get("/yandex/callback")
async def yandex_callback(request: Request, db: AsyncSession = Depends(get_db)):
    """Обрабатывает callback от Яндекса: находит/создаёт пользователя, выдаёт токен."""
    sso = get_yandex_sso()
    async with sso:
        try:
            openid = await sso.verify_and_process(request)
        except Exception as e:
            raise HTTPException(400, f"Ошибка авторизации: {str(e)}")

    if not openid or not openid.id:
        raise HTTPException(400, "Яндекс не вернул идентификатор пользователя")

    # Ищем пользователя по oauth_provider + oauth_id
    stmt = select(User).where(
        User.oauth_provider == "yandex",
        User.oauth_id == openid.id,
    )
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    if not user:
        # Создаём нового пользователя
        # Username: генерируем из email или id, проверяем уникальность
        base_username = (openid.email or f"yandex_{openid.id}").split("@")[0].lower()
        base_username = "".join(c for c in base_username if c.isalnum() or c == "_")[:15] or "yandex_user"

        # Проверяем, не занят ли username
        username = base_username
        counter = 1
        while True:
            check = await db.execute(select(User).where(User.username == username))
            if not check.scalar_one_or_none():
                break
            username = f"{base_username[:12]}_{counter}"
            counter += 1

        user = User(
            username=username,
            email=openid.email,
            oauth_provider="yandex",
            oauth_id=openid.id,
            password_hash=None,  # OAuth-only пользователь
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)

    # Выдаём JWT и редиректим в приложение
    token = make_token(str(user.id))
    return RedirectResponse(url=f"/app?token={token}", status_code=302)
