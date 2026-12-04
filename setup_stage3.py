import os

files = {

# ─── Config ────────────────────────────────────────────────────────────────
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

    oauth_yandex_client_id: str = ""
    oauth_yandex_client_secret: str = ""
    oauth_yandex_redirect_uri: str = "http://localhost:8000/api/v1/auth/oauth/yandex/callback"

    # ЮKassa
    yookassa_shop_id: str = ""
    yookassa_secret_key: str = ""
    yookassa_return_url: str = "http://localhost:8000/billing/success"


settings = Settings()
''',

# ─── Модели ────────────────────────────────────────────────────────────────
"app/db/models/subscription.py": '''import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Numeric, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Subscription(Base):
    __tablename__ = "subscriptions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True, nullable=False
    )
    plan: Mapped[str] = mapped_column(String(10), default="pro", nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)
    # Сохраняем для будущих автоплатежей (пока не используем)
    yookassa_payment_method_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    current_period_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    current_period_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    yookassa_payment_id: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    amount: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="RUB", nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)
    is_recurring: Mapped[bool] = mapped_column(default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )
''',

"app/db/models/__init__.py": '''from app.db.base import Base
from app.db.models.album import Album, AlbumMember
from app.db.models.subscription import Payment, Subscription
from app.db.models.user import User

__all__ = ["Base", "User", "Album", "AlbumMember", "Subscription", "Payment"]
''',

# ─── Сервис платежей ───────────────────────────────────────────────────────
"app/services/payment_service.py": '''import logging
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from yookassa import Configuration, Payment as YooPayment

from app.config import settings
from app.db.models import Payment, Subscription, User

logger = logging.getLogger(__name__)

# Настраиваем ЮKassa при импорте
Configuration.account_id = settings.yookassa_shop_id
Configuration.secret_key = settings.yookassa_secret_key


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


async def create_payment(db: AsyncSession, user: User) -> dict:
    """Создаёт платёж в ЮKassa, возвращает confirmation_url и payment_id."""
    idempotence_key = str(uuid.uuid4())
    payment = YooPayment.create(
        {
            "amount": {"value": f"{settings.pro_price_rub}.00", "currency": "RUB"},
            "confirmation": {
                "type": "redirect",
                "return_url": settings.yookassa_return_url,
            },
            "capture": True,
            "description": f"Pair Album Pro — {user.username}",
            "metadata": {"user_id": str(user.id)},
            "save_payment_method": True,  # сохраняем для будущих автоплатежей
        },
        idempotence_key,
    )

    # Сохраняем платёж в БД (pending)
    db_payment = Payment(
        user_id=user.id,
        yookassa_payment_id=payment.id,
        amount=float(payment.amount.value),
        currency=payment.amount.currency,
        status="pending",
        is_recurring=False,
    )
    db.add(db_payment)
    await db.commit()

    return {
        "payment_id": payment.id,
        "confirmation_url": payment.confirmation.confirmation_url,
    }


async def handle_webhook(db: AsyncSession, event: dict) -> None:
    """Обрабатывает вебхук от ЮKassa. Идемпотентно."""
    event_type = event.get("event")
    obj = event.get("object", {})
    payment_id = obj.get("id")
    if not payment_id:
        logger.warning("Webhook without payment id: %s", event)
        return

    # Ищем платёж в БД
    result = await db.execute(select(Payment).where(Payment.yookassa_payment_id == payment_id))
    db_payment = result.scalar_one_or_none()
    if not db_payment:
        logger.warning("Webhook for unknown payment: %s", payment_id)
        return

    # Идемпотентность: если уже обработан — выходим
    if db_payment.status == "succeeded" and event_type == "payment.succeeded":
        logger.info("Payment %s already processed", payment_id)
        return

    if event_type == "payment.succeeded":
        db_payment.status = "succeeded"
        user_id = uuid.UUID(obj["metadata"]["user_id"])
        method_id = obj.get("payment_method", {}).get("id")

        # Активируем / продлеваем подписку
        result = await db.execute(select(Subscription).where(Subscription.user_id == user_id))
        sub = result.scalar_one_or_none()

        now = _utcnow()
        if sub and sub.status == "active" and sub.current_period_end > now:
            # Продление: добавляем месяц к текущей дате окончания
            sub.current_period_end = sub.current_period_end + timedelta(days=30)
        else:
            # Новая подписка
            if not sub:
                sub = Subscription(user_id=user_id, plan="pro", status="active",
                                   current_period_start=now, current_period_end=now + timedelta(days=30))
                db.add(sub)
            else:
                sub.status = "active"
                sub.current_period_start = now
                sub.current_period_end = now + timedelta(days=30)

        if method_id:
            sub.yookassa_payment_method_id = method_id

        # Обновляем users.plan
        result = await db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        if user:
            user.plan = "pro"

    elif event_type == "payment.canceled":
        db_payment.status = "canceled"

    await db.commit()
    logger.info("Webhook processed: %s for payment %s", event_type, payment_id)


async def get_subscription_status(db: AsyncSession, user: User) -> dict:
    """Возвращает текущий статус подписки пользователя."""
    result = await db.execute(select(Subscription).where(Subscription.user_id == user.id))
    sub = result.scalar_one_or_none()
    if not sub:
        return {"plan": user.plan, "status": "none", "current_period_end": None}
    return {
        "plan": sub.plan,
        "status": sub.status,
        "current_period_end": sub.current_period_end.isoformat(),
    }


async def cancel_subscription(db: AsyncSession, user: User) -> bool:
    """Отменяет подписку. Работает до конца оплаченного периода."""
    result = await db.execute(select(Subscription).where(Subscription.user_id == user.id))
    sub = result.scalar_one_or_none()
    if not sub or sub.status != "active":
        return False
    sub.status = "canceled"
    await db.commit()
    return True
''',

# ─── API платежей ──────────────────────────────────────────────────────────
"app/api/v1/billing.py": '''from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import current_user
from app.db.models import User
from app.db.session import get_db
from app.services import payment_service

router = APIRouter(prefix="/billing", tags=["billing"])


@router.post("/subscribe")
async def subscribe(user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    if user.plan == "pro":
        raise HTTPException(400, "У вас уже активна подписка Pro")
    try:
        result = await payment_service.create_payment(db, user)
    except Exception as e:
        raise HTTPException(500, f"Ошибка ЮKassa: {str(e)}")
    return result


@router.post("/webhook/yookassa")
async def yookassa_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    """Вебхук от ЮKassa. Не требует авторизации."""
    event = await request.json()
    await payment_service.handle_webhook(db, event)
    return {"status": "ok"}


@router.get("/status")
async def status(user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    return await payment_service.get_subscription_status(db, user)


@router.post("/cancel")
async def cancel(user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    ok = await payment_service.cancel_subscription(db, user)
    if not ok:
        raise HTTPException(400, "Нет активной подписки")
    return {"status": "canceled"}
''',

# ─── Лимиты в album_service ────────────────────────────────────────────────
"app/services/album_service.py": '''import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Album, AlbumMember, User


class PlanLimitExceeded(Exception):
    """Пользователь превысил лимит тарифа Free."""
    pass


async def create_album(db: AsyncSession, title: str, owner: User) -> Album:
    # Лимит: Free — только 1 альбом
    if owner.plan == "free":
        result = await db.execute(
            select(func.count(AlbumMember.album_id)).where(AlbumMember.user_id == owner.id)
        )
        count = result.scalar() or 0
        if count >= 1:
            raise PlanLimitExceeded("На тарифе Free доступен только 1 альбом. Оформите Pro для безлимита.")

    album = Album(title=title.strip() or "Новый альбом", owner_id=owner.id)
    db.add(album)
    await db.flush()
    db.add(AlbumMember(album_id=album.id, user_id=owner.id, role="owner"))
    await db.commit()
    await db.refresh(album)
    return album


async def list_albums_for_user(db: AsyncSession, user_id: uuid.UUID) -> list[dict]:
    member_count_sq = (
        select(func.count(AlbumMember.user_id))
        .where(AlbumMember.album_id == Album.id)
        .correlate(Album)
        .scalar_subquery()
    )
    stmt = (
        select(Album, User.username, member_count_sq.label("member_count"))
        .join(AlbumMember, AlbumMember.album_id == Album.id)
        .join(User, User.id == Album.owner_id)
        .where(AlbumMember.user_id == user_id)
        .order_by(Album.updated_at.desc())
    )
    result = await db.execute(stmt)
    return [
        {
            "id": str(album.id),
            "title": album.title,
            "owner_id": str(album.owner_id),
            "owner_username": owner_username,
            "member_count": member_count,
            "created_at": album.created_at.isoformat(),
            "updated_at": album.updated_at.isoformat(),
        }
        for album, owner_username, member_count in result.all()
    ]


async def get_album_for_user(db: AsyncSession, album_id: str, user_id: uuid.UUID) -> Album | None:
    try:
        aid = uuid.UUID(album_id)
    except (ValueError, TypeError):
        return None
    stmt = (
        select(Album)
        .join(AlbumMember, AlbumMember.album_id == Album.id)
        .where(Album.id == aid, AlbumMember.user_id == user_id)
    )
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def save_album_pages(db: AsyncSession, album_id: str, user_id: uuid.UUID, pages_json: str) -> bool:
    import json
    try:
        pages = json.loads(pages_json)
    except json.JSONDecodeError:
        return False
    album = await get_album_for_user(db, album_id, user_id)
    if not album:
        return False
    album.pages_json = pages
    await db.commit()
    return True


async def delete_album(db: AsyncSession, album_id: str, user_id: uuid.UUID) -> bool:
    try:
        aid = uuid.UUID(album_id)
    except (ValueError, TypeError):
        return False
    result = await db.execute(select(Album).where(Album.id == aid, Album.owner_id == user_id))
    album = result.scalar_one_or_none()
    if not album:
        return False
    await db.delete(album)
    await db.commit()
    return True


async def find_user(db: AsyncSession, query: str) -> User | None:
    q = query.strip()
    stmt = select(User).where((User.username == q.lower()) | (User.id == _try_uuid(q)))
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


def _try_uuid(s: str) -> uuid.UUID:
    try:
        return uuid.UUID(s)
    except (ValueError, TypeError):
        return uuid.UUID(int=0)


async def add_member(db: AsyncSession, album_id: str, user_id: uuid.UUID) -> bool:
    try:
        aid = uuid.UUID(album_id)
    except (ValueError, TypeError):
        return False
    existing = await db.execute(
        select(AlbumMember).where(AlbumMember.album_id == aid, AlbumMember.user_id == user_id)
    )
    if existing.scalar_one_or_none():
        return False
    db.add(AlbumMember(album_id=aid, user_id=user_id, role="editor"))
    await db.commit()
    return True


async def get_members(db: AsyncSession, album_id: str) -> list[dict]:
    try:
        aid = uuid.UUID(album_id)
    except (ValueError, TypeError):
        return []
    stmt = (
        select(AlbumMember, User.username)
        .join(User, User.id == AlbumMember.user_id)
        .where(AlbumMember.album_id == aid)
        .order_by(AlbumMember.joined_at)
    )
    result = await db.execute(stmt)
    return [
        {
            "user_id": str(m.user_id),
            "username": username,
            "role": m.role,
            "joined_at": m.joined_at.isoformat(),
        }
        for m, username in result.all()
    ]


async def remove_member(db: AsyncSession, album_id: str, target_id: str, requester_id: uuid.UUID) -> str:
    try:
        aid = uuid.UUID(album_id)
        tid = uuid.UUID(target_id)
    except (ValueError, TypeError):
        return "not_found"
    album = await db.get(Album, aid)
    if not album:
        return "not_found"
    is_owner = album.owner_id == requester_id
    is_self = requester_id == tid
    if not is_owner and not is_self:
        return "forbidden"
    if tid == album.owner_id:
        return "forbidden"
    stmt = select(AlbumMember).where(AlbumMember.album_id == aid, AlbumMember.user_id == tid)
    result = await db.execute(stmt)
    member = result.scalar_one_or_none()
    if not member:
        return "not_found"
    await db.delete(member)
    await db.commit()
    return "left" if is_self else "removed"
''',

# ─── Роутер ────────────────────────────────────────────────────────────────
"app/api/v1/router.py": '''from fastapi import APIRouter

from app.api.v1 import albums, auth, billing, oauth, uploads

router = APIRouter(prefix="/api/v1")
router.include_router(auth.router)
router.include_router(oauth.router)
router.include_router(albums.router)
router.include_router(billing.router)
router.include_router(uploads.router)


@router.get("/health")
async def health() -> dict:
    return {"status": "ok", "service": "pair-album"}
''',

# ─── Обновляем album router: обработка PlanLimitExceeded ────────────────────
"app/api/v1/albums.py": '''from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import current_user
from app.db.models import User
from app.db.session import get_db
from app.schemas.album import (
    AlbumCreate, AlbumDetail, AlbumListItem, AlbumUpdate, InvitePayload, MemberInfo,
)
from app.services import album_service

router = APIRouter(prefix="/albums", tags=["albums"])


@router.get("", response_model=list[AlbumListItem])
async def list_albums(user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    return await album_service.list_albums_for_user(db, user.id)


@router.post("", response_model=AlbumDetail)
async def create_album(
    data: AlbumCreate, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)
):
    try:
        album = await album_service.create_album(db, data.title, user)
    except album_service.PlanLimitExceeded as e:
        raise HTTPException(403, str(e))
    import json
    return AlbumDetail(
        id=str(album.id),
        title=album.title,
        owner_id=str(album.owner_id),
        owner_username=user.username,
        pages_json=json.dumps(album.pages_json),
        created_at=album.created_at.isoformat(),
        updated_at=album.updated_at.isoformat(),
    )


@router.get("/{album_id}", response_model=AlbumDetail)
async def get_album(
    album_id: str, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)
):
    album = await album_service.get_album_for_user(db, album_id, user.id)
    if not album:
        raise HTTPException(404, "Альбом не найден или нет доступа")
    import json
    owner = await db.get(User, album.owner_id)
    return AlbumDetail(
        id=str(album.id),
        title=album.title,
        owner_id=str(album.owner_id),
        owner_username=owner.username if owner else "?",
        pages_json=json.dumps(album.pages_json),
        created_at=album.created_at.isoformat(),
        updated_at=album.updated_at.isoformat(),
    )


@router.put("/{album_id}")
async def save_album(
    album_id: str, data: AlbumUpdate,
    user: User = Depends(current_user), db: AsyncSession = Depends(get_db),
):
    ok = await album_service.save_album_pages(db, album_id, user.id, data.pages_json)
    if not ok:
        raise HTTPException(404, "Нет доступа или неверный формат")
    return {"status": "saved"}


@router.delete("/{album_id}")
async def delete_album(
    album_id: str, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)
):
    ok = await album_service.delete_album(db, album_id, user.id)
    if not ok:
        raise HTTPException(404, "Нет прав или альбом не найден")
    return {"status": "deleted"}


@router.get("/{album_id}/members")
async def list_members(
    album_id: str, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)
):
    album = await album_service.get_album_for_user(db, album_id, user.id)
    if not album:
        raise HTTPException(404, "Нет доступа")
    members = await album_service.get_members(db, album_id)
    return {"members": members, "owner_id": str(album.owner_id)}


@router.post("/{album_id}/members")
async def invite_member(
    album_id: str, data: InvitePayload,
    user: User = Depends(current_user), db: AsyncSession = Depends(get_db),
):
    album = await album_service.get_album_for_user(db, album_id, user.id)
    if not album:
        raise HTTPException(404, "Нет доступа")
    target = await album_service.find_user(db, data.query)
    if not target:
        raise HTTPException(404, "Пользователь не найден (пусть зарегистрируется)")
    if target.id == user.id:
        raise HTTPException(400, "Вы уже участник")
    added = await album_service.add_member(db, album_id, target.id)
    if not added:
        raise HTTPException(409, "Пользователь уже в альбоме")
    return {"status": "invited", "user": {"id": str(target.id), "username": target.username}}


@router.delete("/{album_id}/members/{target_id}")
async def remove_member(
    album_id: str, target_id: str,
    user: User = Depends(current_user), db: AsyncSession = Depends(get_db),
):
    result = await album_service.remove_member(db, album_id, target_id, user.id)
    if result == "not_found":
        raise HTTPException(404, "Не найдено")
    if result == "forbidden":
        raise HTTPException(403, "Нельзя удалить этого участника")
    return {"status": result}
''',

# ─── Страницы успеха/неудачи ───────────────────────────────────────────────
"app/pages/router.py": '''from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.config import settings

router = APIRouter(include_in_schema=False)
templates = Jinja2Templates(directory="templates")


def _ctx(request: Request, **extra) -> dict:
    base = {
        "app_name": settings.app_name,
        "base_url": settings.base_url,
        "legal_entity": settings.legal_entity,
        "legal_inn": settings.legal_inn,
        "legal_email": settings.legal_email,
        "pro_price_rub": settings.pro_price_rub,
        "current_year": 2025,
    }
    base.update(extra)
    return base


def _render(request: Request, template: str, **extra) -> HTMLResponse:
    return templates.TemplateResponse(request=request, name=template, context=_ctx(request, **extra))


@router.get("/", response_class=HTMLResponse)
async def landing(request: Request):
    return _render(request, "landing.html", page="landing")


@router.get("/app", response_class=HTMLResponse)
async def app_page(request: Request):
    return _render(request, "app.html", page="app")


@router.get("/pricing", response_class=HTMLResponse)
async def pricing(request: Request):
    return _render(request, "pricing.html", page="pricing")


@router.get("/privacy", response_class=HTMLResponse)
async def privacy(request: Request):
    return _render(request, "privacy.html", page="privacy")


@router.get("/terms", response_class=HTMLResponse)
async def terms(request: Request):
    return _render(request, "terms.html", page="terms")


@router.get("/cookies", response_class=HTMLResponse)
async def cookies(request: Request):
    return _render(request, "cookies.html", page="cookies")


@router.get("/billing/success", response_class=HTMLResponse)
async def billing_success(request: Request):
    return _render(request, "billing_success.html", page="billing")


@router.get("/billing/fail", response_class=HTMLResponse)
async def billing_fail(request: Request):
    return _render(request, "billing_fail.html", page="billing")
''',

"templates/billing_success.html": '''{% extends "base.html" %}
{% block title %}Оплата успешна — {{ app_name }}{% endblock %}

{% block content %}
<section class="page-section">
  <div class="container" style="max-width: 560px; text-align: center;">
    <div style="font-size: 80px; margin-bottom: 20px;">🎉</div>
    <h1>Оплата прошла успешно!</h1>
    <p class="lead">Pro-подписка активирована. Теперь вам доступны безлимит альбомов и премиум-стикеры.</p>
    <a href="/app" class="btn primary large" style="margin-top: 20px;">Вернуться в приложение</a>
  </div>
</section>
{% endblock %}
''',

"templates/billing_fail.html": '''{% extends "base.html" %}
{% block title %}Оплата не прошла — {{ app_name }}{% endblock %}

{% block content %}
<section class="page-section">
  <div class="container" style="max-width: 560px; text-align: center;">
    <div style="font-size: 80px; margin-bottom: 20px;">😔</div>
    <h1>Оплата не прошла</h1>
    <p class="lead">Что-то пошло не так. Попробуйте ещё раз или напишите в поддержку — {{ legal_email }}.</p>
    <a href="/pricing" class="btn primary large" style="margin-top: 20px;">Попробовать снова</a>
  </div>
</section>
{% endblock %}
''',

# ─── Тесты ─────────────────────────────────────────────────────────────────
"tests/test_billing.py": '''import pytest


@pytest.mark.asyncio
async def test_subscribe_requires_auth(client):
    resp = await client.post("/api/v1/billing/subscribe")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_billing_status_free(client, auth_user):
    resp = await client.get(
        "/api/v1/billing/status",
        headers={"Authorization": f"Bearer {auth_user['token']}"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["plan"] == "free"


@pytest.mark.asyncio
async def test_free_user_can_create_only_one_album(client, auth_user):
    headers = {"Authorization": f"Bearer {auth_user['token']}"}
    r1 = await client.post("/api/v1/albums", json={"title": "Первый"}, headers=headers)
    assert r1.status_code == 200
    r2 = await client.post("/api/v1/albums", json={"title": "Второй"}, headers=headers)
    assert r2.status_code == 403
    assert "Pro" in r2.json()["detail"]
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
print("  1) pip install yookassa")
print("  2) alembic revision --autogenerate -m 'subscriptions + payments'")
print("  3) alembic upgrade head")
print("  4) pytest --cache-clear -v")
print("  5) uvicorn app.main:app --reload")