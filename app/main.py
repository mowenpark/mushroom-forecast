"""FastAPI application entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.api import api_router
from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from app.db.session import engine
from app.db.init_db import check_db_connection, init_db
from app.db.session import AsyncSessionLocal
from app.schemas.common import HealthCheck

# Configure logging
configure_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    # Startup
    logger.info("Starting application", app_name=settings.APP_NAME, environment=settings.ENVIRONMENT)

    # Initialize database
    async with AsyncSessionLocal() as session:
        try:
            # Check connection
            is_connected = await check_db_connection(session)
            if is_connected:
                logger.info("Database connection established")
                # Initialize PostGIS if needed
                await init_db(session)
            else:
                logger.error("Failed to connect to database")
        except Exception as e:
            logger.error("Database initialization failed", error=str(e))

    yield

    # Shutdown
    logger.info("Shutting down application")
    await engine.dispose()


# Create FastAPI application
app = FastAPI(
    title=settings.APP_NAME,
    description="Geospatial ML application for predicting edible mushroom occurrences",
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
)

# Configure CORS
if settings.BACKEND_CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[str(origin) for origin in settings.BACKEND_CORS_ORIGINS],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )


@app.get("/health", response_model=HealthCheck, tags=["health"])
async def health_check() -> HealthCheck:
    """Health check endpoint."""

    # Check database connection
    db_status = "unknown"
    try:
        async with AsyncSessionLocal() as session:
            is_connected = await check_db_connection(session)
            db_status = "healthy" if is_connected else "unhealthy"
    except Exception as e:
        logger.error("Health check database error", error=str(e))
        db_status = "unhealthy"

    # Check cache connection
    cache_status = "disabled"
    if settings.CACHE_ENABLED and settings.REDIS_URL:
        try:
            # TODO: Add Redis health check
            cache_status = "healthy"
        except Exception:
            cache_status = "unhealthy"

    return HealthCheck(
        status="healthy" if db_status == "healthy" else "degraded",
        version="0.1.0",
        database=db_status,
        cache=cache_status,
    )


# Include API router
app.include_router(api_router, prefix=settings.API_V1_PREFIX)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_config=None,  # Use our custom logging configuration
    )
