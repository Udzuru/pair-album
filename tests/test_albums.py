import pytest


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
