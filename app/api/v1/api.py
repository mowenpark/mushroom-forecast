"""API v1 router configuration."""

from fastapi import APIRouter

from app.api.v1.endpoints import observations, weather, predictions, species

api_router = APIRouter()

# Include all endpoint routers
api_router.include_router(
    species.router,
    prefix="/species",
    tags=["species"]
)

api_router.include_router(
    observations.router,
    prefix="/observations",
    tags=["observations"]
)

api_router.include_router(
    weather.router,
    prefix="/weather",
    tags=["weather"]
)

api_router.include_router(
    predictions.router,
    prefix="/predictions",
    tags=["predictions"]
)
