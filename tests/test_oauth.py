import pytest


@pytest.mark.asyncio
async def test_yandex_login_redirects(client):
    """Проверяет, что /login редиректит на Яндекс (302)."""
    resp = await client.get("/api/v1/auth/oauth/yandex/login", follow_redirects=False)
    assert resp.status_code in (302, 303, 307)
    assert "oauth.yandex" in resp.headers.get("location", "")