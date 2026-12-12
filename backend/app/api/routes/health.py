from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(tags=["System"])


class HealthResponse(BaseModel):
    status: str


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Check service liveness",
)
async def health_check() -> HealthResponse:
    """Return service health status for local verification and Docker healthchecks."""
    return HealthResponse(status="healthy")