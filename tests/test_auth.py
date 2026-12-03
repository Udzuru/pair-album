import pytest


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
