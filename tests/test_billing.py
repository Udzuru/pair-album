import pytest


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
