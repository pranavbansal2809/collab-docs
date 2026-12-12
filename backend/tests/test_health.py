from httpx import AsyncClient


async def test_health_endpoint_returns_healthy(async_client: AsyncClient) -> None:
    """Verify GET /health returns HTTP 200 and exact expected JSON contract."""
    response = await async_client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}