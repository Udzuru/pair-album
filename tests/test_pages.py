import pytest


@pytest.mark.asyncio
async def test_landing_loads(client):
    resp = await client.get("/")
    assert resp.status_code == 200
    assert "Pair Album" in resp.text


@pytest.mark.asyncio
async def test_app_page_loads(client):
    resp = await client.get("/app")
    assert resp.status_code == 200
    assert "Редактор" in resp.text


@pytest.mark.asyncio
async def test_legal_pages_load(client):
    for path in ["/privacy", "/terms", "/cookies", "/pricing"]:
        resp = await client.get(path)
        assert resp.status_code == 200, f"{path} returned {resp.status_code}"