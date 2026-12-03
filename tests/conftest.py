import os
import tempfile

import pytest_asyncio
from httpx import ASGITransport, AsyncClient

# Переменные окружения ДО импорта app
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


@pytest_asyncio.fixture(scope="session")
async def auth_user(setup_db):
    """Регистрируется ОДИН раз за сессию, переиспользуется во всех тестах."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        resp = await c.post(
            "/api/v1/auth/register",
            json={"username": "testuser", "password": "secret123"},
        )
        # Должно быть 200. Если 409 — БД грязная (запусти с --cache-clear)
        assert resp.status_code == 200, f"Register failed: {resp.status_code} {resp.text}"
        data = resp.json()
        return {"id": data["id"], "username": data["username"], "token": data["token"]}