from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from main import app


@pytest.fixture(scope="session", autouse=True)
def init_telemetry_store(tmp_path_factory):
    """
    Initialise the telemetry SQLite store in a temporary directory for the
    test session.  The real lifespan is not called by ASGITransport, so this
    fixture replaces the startup step for the store only.
    """
    tmp = tmp_path_factory.mktemp("telemetry")
    from services.telemetry import store
    store.setup_store(str(tmp / "test.db"))


@pytest.fixture(scope="session", autouse=True)
def init_runtime_stores(tmp_path_factory):
    """
    Initialise the persistent audit store and preferences in a temporary
    directory so tests don't write to ~/.baby.
    """
    tmp = tmp_path_factory.mktemp("runtime")
    from services.runtime import audit_store, preferences as prefs_svc
    audit_store.setup_audit_store(str(tmp))
    prefs_svc.setup_preferences(str(tmp))


@pytest.fixture
async def client() -> AsyncClient:
    """Async HTTP test client wired directly to the ASGI app (no network)."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c
