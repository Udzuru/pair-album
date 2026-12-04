import os

files = {

"app/schemas/__init__.py": "",

"app/schemas/auth.py": '''from pydantic import BaseModel, Field


class RegisterPayload(BaseModel):
    username: str = Field(min_length=3, max_length=20, pattern=r"^[a-zA-Z0-9_]+$")
    password: str = Field(min_length=6, max_length=128)


class LoginPayload(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    token: str
    id: str
    username: str
''',

"app/schemas/user.py": '''from pydantic import BaseModel


class UserPublic(BaseModel):
    id: str
    username: str


class UserMe(BaseModel):
    id: str
    username: str
    plan: str
    is_admin: bool
''',

"app/schemas/album.py": '''from pydantic import BaseModel, Field


class AlbumCreate(BaseModel):
    title: str = Field(default="Новый альбом", max_length=100)


class AlbumUpdate(BaseModel):
    pages_json: str


class InvitePayload(BaseModel):
    query: str


class AlbumListItem(BaseModel):
    id: str
    title: str
    owner_id: str
    owner_username: str
    member_count: int
    created_at: str
    updated_at: str


class AlbumDetail(BaseModel):
    id: str
    title: str
    owner_id: str
    owner_username: str
    pages_json: str
    created_at: str
    updated_at: str


class MemberInfo(BaseModel):
    user_id: str
    username: str
    role: str
    joined_at: str
''',

"app/services/__init__.py": "",

"app/services/auth_service.py": '''import re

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
''',

"app/services/album_service.py": '''import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models import Album, AlbumMember, User


async def create_album(db: AsyncSession, title: str, owner: User) -> Album:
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


async def get_album_for_user(
    db: AsyncSession, album_id: str, user_id: uuid.UUID
) -> Album | None:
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


async def save_album_pages(
    db: AsyncSession, album_id: str, user_id: uuid.UUID, pages_json: str
) -> bool:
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
        select(AlbumMember).where(
            AlbumMember.album_id == aid, AlbumMember.user_id == user_id
        )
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


async def remove_member(
    db: AsyncSession, album_id: str, target_id: str, requester_id: uuid.UUID
) -> str:
    """Returns: 'removed' | 'left' | 'forbidden' | 'not_found'."""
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
    stmt = select(AlbumMember).where(
        AlbumMember.album_id == aid, AlbumMember.user_id == tid
    )
    result = await db.execute(stmt)
    member = result.scalar_one_or_none()
    if not member:
        return "not_found"
    await db.delete(member)
    await db.commit()
    return "left" if is_self else "removed"
''',

"app/api/v1/auth.py": '''from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import current_user
from app.core.rate_limit import check_rate_limit
from app.db.models import User
from app.db.session import get_db
from app.schemas.auth import LoginPayload, RegisterPayload, TokenResponse
from app.schemas.user import UserMe
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


@router.post("/register", response_model=TokenResponse)
async def register(
    data: RegisterPayload, request: Request, db: AsyncSession = Depends(get_db)
):
    ip = _client_ip(request)
    if not check_rate_limit(f"reg:{ip}", limit=5, window_sec=300):
        raise HTTPException(429, "Слишком много попыток регистрации")
    user = await auth_service.register(db, data.username, data.password)
    if not user:
        raise HTTPException(409, "Имя занято или недопустимо (3-20: a-z, 0-9, _)")
    return TokenResponse(token=auth_service.issue_token(user), id=str(user.id), username=user.username)


@router.post("/login", response_model=TokenResponse)
async def login(data: LoginPayload, request: Request, db: AsyncSession = Depends(get_db)):
    ip = _client_ip(request)
    if not check_rate_limit(f"login:{ip}", limit=10, window_sec=60):
        raise HTTPException(429, "Слишком много попыток, подождите минуту")
    user = await auth_service.authenticate(db, data.username, data.password)
    if not user:
        raise HTTPException(401, "Неверное имя или пароль")
    return TokenResponse(token=auth_service.issue_token(user), id=str(user.id), username=user.username)


@router.get("/me", response_model=UserMe)
async def me(user: User = Depends(current_user)):
    return UserMe(id=str(user.id), username=user.username, plan=user.plan, is_admin=user.is_admin)
''',

"app/api/v1/albums.py": '''from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import current_user
from app.db.models import User
from app.db.session import get_db
from app.schemas.album import (
    AlbumCreate,
    AlbumDetail,
    AlbumListItem,
    AlbumUpdate,
    InvitePayload,
    MemberInfo,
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
    album = await album_service.create_album(db, data.title, user)
    return AlbumDetail(
        id=str(album.id),
        title=album.title,
        owner_id=str(album.owner_id),
        owner_username=user.username,
        pages_json=str(album.pages_json).replace("'", '"'),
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
    album_id: str,
    data: AlbumUpdate,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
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
    album_id: str,
    data: InvitePayload,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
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
    album_id: str,
    target_id: str,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await album_service.remove_member(db, album_id, target_id, user.id)
    if result == "not_found":
        raise HTTPException(404, "Не найдено")
    if result == "forbidden":
        raise HTTPException(403, "Нельзя удалить этого участника")
    return {"status": result}
''',

"app/api/v1/uploads.py": '''import os
import uuid

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app.api.deps import current_user
from app.config import settings
from app.db.models import User

router = APIRouter(prefix="/upload", tags=["uploads"])

ALLOWED_EXT = {".jpg", ".jpeg", ".png", ".webp", ".gif"}


@router.post("")
async def upload_image(
    file: UploadFile = File(...), user: User = Depends(current_user)
):
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_EXT:
        ext = ".jpg"
    content = await file.read(settings.max_upload_bytes + 1)
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(413, "Файл больше 10 МБ")
    os.makedirs(settings.upload_dir, exist_ok=True)
    filename = uuid.uuid4().hex + ext
    filepath = os.path.join(settings.upload_dir, filename)
    with open(filepath, "wb") as f:
        f.write(content)
    return {"url": "/static/uploads/" + filename}
''',

"app/core/rate_limit.py": '''import time
from collections import defaultdict

_buckets: dict = defaultdict(list)


def check_rate_limit(key: str, limit: int = 5, window_sec: int = 60) -> bool:
    now = time.time()
    _buckets[key] = [t for t in _buckets[key] if now - t < window_sec]
    if len(_buckets[key]) >= limit:
        return False
    _buckets[key].append(now)
    return True
''',

"app/api/v1/router.py": '''from fastapi import APIRouter

from app.api.v1 import albums, auth, uploads

router = APIRouter(prefix="/api/v1")
router.include_router(auth.router)
router.include_router(albums.router)
router.include_router(uploads.router)


@router.get("/health")
async def health() -> dict:
    return {"status": "ok", "service": "pair-album"}
''',

"tests/__init__.py": "",

"tests/conftest.py": '''import os
import tempfile

import pytest_asyncio
from httpx import ASGITransport, AsyncClient

os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///" + tempfile.mktemp(suffix=".db")
os.environ["SECRET_KEY"] = "test-secret-key-min-32-chars-long-xxxxx"

from app.db.models import Base  # noqa: E402
from app.db.session import engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest_asyncio.fixture(scope="session", autouse=True)
async def setup_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


@pytest_asyncio.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest_asyncio.fixture
async def auth_user(client):
    resp = await client.post(
        "/api/v1/auth/register",
        json={"username": "testuser", "password": "secret123"},
    )
    data = resp.json()
    return {"id": data["id"], "username": data["username"], "token": data["token"]}
''',

"tests/test_auth.py": '''import pytest


@pytest.mark.asyncio
async def test_register_creates_user(client):
    resp = await client.post(
        "/api/v1/auth/register", json={"username": "alice", "password": "secret123"}
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["username"] == "alice"
    assert "token" in data


@pytest.mark.asyncio
async def test_register_duplicate_fails(client, auth_user):
    resp = await client.post(
        "/api/v1/auth/register",
        json={"username": auth_user["username"], "password": "secret123"},
    )
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_login_success(client, auth_user):
    resp = await client.post(
        "/api/v1/auth/login",
        json={"username": auth_user["username"], "password": "secret123"},
    )
    assert resp.status_code == 200
    assert "token" in resp.json()


@pytest.mark.asyncio
async def test_login_wrong_password(client, auth_user):
    resp = await client.post(
        "/api/v1/auth/login",
        json={"username": auth_user["username"], "password": "wrong"},
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_me_requires_token(client):
    resp = await client.get("/api/v1/auth/me")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_me_with_token(client, auth_user):
    resp = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {auth_user['token']}"},
    )
    assert resp.status_code == 200
    assert resp.json()["username"] == auth_user["username"]
''',

"tests/test_albums.py": '''import pytest


@pytest.mark.asyncio
async def test_create_album(client, auth_user):
    resp = await client.post(
        "/api/v1/albums",
        json={"title": "Наше лето"},
        headers={"Authorization": f"Bearer {auth_user['token']}"},
    )
    assert resp.status_code == 200
    assert resp.json()["title"] == "Наше лето"


@pytest.mark.asyncio
async def test_list_albums(client, auth_user):
    headers = {"Authorization": f"Bearer {auth_user['token']}"}
    await client.post("/api/v1/albums", json={"title": "A"}, headers=headers)
    await client.post("/api/v1/albums", json={"title": "B"}, headers=headers)
    resp = await client.get("/api/v1/albums", headers=headers)
    assert resp.status_code == 200
    titles = {a["title"] for a in resp.json()}
    assert {"A", "B"}.issubset(titles)


@pytest.mark.asyncio
async def test_invite_and_access(client, auth_user):
    # Второй пользователь
    r2 = await client.post(
        "/api/v1/auth/register", json={"username": "bob", "password": "secret123"}
    )
    bob = r2.json()

    # Alice создаёт альбом и приглашает bob
    headers1 = {"Authorization": f"Bearer {auth_user['token']}"}
    album = (
        await client.post("/api/v1/albums", json={"title": "Shared"}, headers=headers1)
    ).json()

    invite = await client.post(
        f"/api/v1/albums/{album['id']}/members",
        json={"query": "bob"},
        headers=headers1,
    )
    assert invite.status_code == 200

    # Bob видит альбом
    headers2 = {"Authorization": f"Bearer {bob['token']}"}
    lst = await client.get("/api/v1/albums", headers=headers2)
    assert any(a["id"] == album["id"] for a in lst.json())


@pytest.mark.asyncio
async def test_non_member_cannot_access(client, auth_user):
    r2 = await client.post(
        "/api/v1/auth/register", json={"username": "charlie", "password": "secret123"}
    )
    charlie = r2.json()

    headers1 = {"Authorization": f"Bearer {auth_user['token']}"}
    album = (
        await client.post("/api/v1/albums", json={"title": "Private"}, headers=headers1)
    ).json()

    headers2 = {"Authorization": f"Bearer {charlie['token']}"}
    resp = await client.get(f"/api/v1/albums/{album['id']}", headers=headers2)
    assert resp.status_code == 404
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
print("  1) pytest -v")
print("  2) uvicorn app.main:app --reload")
print("  3) Откройте http://localhost:8000/docs - увидите все endpoints")