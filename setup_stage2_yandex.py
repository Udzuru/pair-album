import os

files = {

"app/config.py": '''from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Pair Album"
    env: str = "dev"
    base_url: str = "http://localhost:8000"

    secret_key: str = "dev-secret-key-change-me-in-prod-min-32-chars"
    token_ttl_hours: int = 168
    pbkdf2_iterations: int = 200_000

    database_url: str = "sqlite+aiosqlite:///./album.db"

    upload_dir: str = "static/uploads"
    max_upload_bytes: int = 10 * 1024 * 1024

    legal_entity: str = "ИП Иванов Иван Иванович"
    legal_inn: str = "000000000000"
    legal_email: str = "support@pair-album.ru"
    pro_price_rub: int = 225

    # OAuth Яндекс
    oauth_yandex_client_id: str = ""
    oauth_yandex_client_secret: str = ""
    oauth_yandex_redirect_uri: str = "http://localhost:8000/api/v1/auth/oauth/yandex/callback"


settings = Settings()
''',

"app/services/oauth_service.py": '''from fastapi_sso.sso.yandex import YandexSSO

from app.config import settings


def get_yandex_sso() -> YandexSSO:
    return YandexSSO(
        client_id=settings.oauth_yandex_client_id,
        client_secret=settings.oauth_yandex_client_secret,
        redirect_uri=settings.oauth_yandex_redirect_uri,
        allow_insecure_http=(settings.env == "dev"),
    )
''',

"app/api/v1/oauth.py": '''from fastapi import APIRouter, Depends, HTTPException, Request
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
''',

"app/api/v1/router.py": '''from fastapi import APIRouter

from app.api.v1 import albums, auth, oauth, uploads

router = APIRouter(prefix="/api/v1")
router.include_router(auth.router)
router.include_router(oauth.router)
router.include_router(albums.router)
router.include_router(uploads.router)


@router.get("/health")
async def health() -> dict:
    return {"status": "ok", "service": "pair-album"}
''',

}

for path, content in files.items():
    parent = os.path.dirname(path) or "."
    os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

print(f"Создано/обновлено файлов: {len(files)}")
print()
print("Дальше:")
print("  1) pip install fastapi-sso")
print("  2) Проверь, что в .env заполнены OAUTH_YANDEX_CLIENT_ID и OAUTH_YANDEX_CLIENT_SECRET")
print("  3) uvicorn app.main:app --reload")
print("  4) Открой http://localhost:8000/app и нажми 'Войти через Яндекс'")