from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.auth import router as auth_router
from app.api.routes.documents import router as documents_router
from app.api.routes.health import router as health_router
from app.core.config import get_settings
from app.core.database import engine
from app.core.logging import setup_logging

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Manage startup and graceful shutdown of shared backend resources."""
    settings = get_settings()
    setup_logging(settings.log_level)
    logger.info(
        "Starting %s in '%s' mode",
        settings.app_name,
        settings.app_env,
    )
    yield
    logger.info("Disposing database connection pool...")
    await engine.dispose()
    logger.info("Shutting down %s cleanly", settings.app_name)


def create_app() -> FastAPI:
    """Application factory pattern for clean testing and multi-instance runs."""
    settings = get_settings()

    application = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        debug=settings.debug,
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(health_router)
    application.include_router(auth_router)
    application.include_router(documents_router)
    return application


app = create_app()