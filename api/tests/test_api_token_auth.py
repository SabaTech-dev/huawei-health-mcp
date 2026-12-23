"""
Tests for the fail-closed api_token Bearer guard (card F-01).

All /api/v1 health-data endpoints plus /auth/refresh and /auth/logout must
reject requests without a valid Bearer token (401), even when api_token is
unset. The health check stays open for monitoring.
"""

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport

from src.config import get_settings
from src.main import app

TEST_TOKEN = "f01-test-token"


@pytest.fixture(autouse=True)
def _api_token(monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "api_token", TEST_TOKEN)
    yield


@pytest_asyncio.fixture
async def anon_client():
    """Client that sends NO Authorization header unless the test adds one."""
    from unittest.mock import AsyncMock, MagicMock

    from src.storage import Storage
    from src.auth import OAuthManager
    from src.huawei_client import HuaweiClient

    import src.main

    src.main.storage = AsyncMock(spec=Storage)
    src.main.oauth_manager = MagicMock(spec=OAuthManager)
    src.main.huawei_client = MagicMock(spec=HuaweiClient)
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            yield client
    finally:
        src.main.storage = None
        src.main.oauth_manager = None
        src.main.huawei_client = None


@pytest.mark.asyncio
async def test_steps_without_token_is_401(anon_client: AsyncClient):
    response = await anon_client.get("/api/v1/steps?date=2026-03-27")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_steps_with_invalid_token_is_401(anon_client: AsyncClient):
    response = await anon_client.get(
        "/api/v1/steps",
        headers={"Authorization": "Bearer wrong-token"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_steps_with_valid_token_is_200(
    anon_client: AsyncClient, mock_huawei_api_response
):
    from unittest.mock import AsyncMock, patch

    mock_client = AsyncMock()
    mock_client.get_steps = AsyncMock(return_value=mock_huawei_api_response)
    with patch("src.main.huawei_client", mock_client):
        response = await anon_client.get(
            "/api/v1/steps?date=2026-03-27",
            headers={"Authorization": f"Bearer {TEST_TOKEN}"},
        )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_summary_without_token_is_401(anon_client: AsyncClient):
    response = await anon_client.get("/api/v1/summary?date=2026-03-27")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_refresh_without_token_is_401(anon_client: AsyncClient):
    response = await anon_client.post("/api/v1/auth/refresh", json={"refresh_token": "x"})
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_logout_without_token_is_401(anon_client: AsyncClient):
    response = await anon_client.post("/api/v1/auth/logout")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_logout_with_valid_token_is_not_401(anon_client: AsyncClient):
    response = await anon_client.post(
        "/api/v1/auth/logout", headers={"Authorization": f"Bearer {TEST_TOKEN}"}
    )
    assert response.status_code != 401


@pytest.mark.asyncio
async def test_unconfigured_api_token_fails_closed(anon_client: AsyncClient):
    settings = get_settings()
    saved = settings.api_token
    settings.api_token = None
    try:
        response = await anon_client.get("/api/v1/steps")
        assert response.status_code == 401
    finally:
        settings.api_token = saved


@pytest.mark.asyncio
async def test_health_check_stays_open(anon_client: AsyncClient):
    """Monitoring endpoint remains unauthenticated."""
    response = await anon_client.get("/api/v1/health")
    assert response.status_code == 200
