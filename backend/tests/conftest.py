from collections.abc import AsyncIterator

from httpx import ASGITransport, AsyncClient
import pytest

from app.main import create_app


@pytest.fixture
async def async_client() -> AsyncIterator[AsyncClient]:
    """Provide an in-memory async HTTP client wired directly to FastAPI's ASGI app."""
    test_app = create_app()
    transport = ASGITransport(app=test_app)
    async with AsyncClient(
        transport=transport,
        base_url="http://testserver",
    ) as client:
        yield client