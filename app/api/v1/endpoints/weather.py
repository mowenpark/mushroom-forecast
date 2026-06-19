"""Weather data API endpoints."""

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy import select, and_, cast
from sqlalchemy.ext.asyncio import AsyncSession
from geoalchemy2 import Geography
from geoalchemy2.functions import ST_MakePoint, ST_SetSRID, ST_DWithin
from geoalchemy2.shape import to_shape

from app.api.deps import get_db_session
from app.models.database.weather import WeatherData as WeatherModel
from app.schemas.weather import WeatherData, WeatherList, WeatherQuery, WeatherFetchRequest
from app.schemas.common import MessageResponse
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter()


@router.get("/", response_model=WeatherList)
async def get_weather_data(
    latitude: float,
    longitude: float,
    start_date: date,
    end_date: date,
    radius_meters: int = 50000,
    db: AsyncSession = Depends(get_db_session),
) -> WeatherList:
    """
    Get weather data for a location and date range.
    Searches within radius_meters of the specified coordinates.
    """

    # WeatherModel.location is Geography; ST_DWithin needs both args as the
    # same type for meter-based radius. Cast the query point to Geography.
    point = cast(
        ST_SetSRID(ST_MakePoint(longitude, latitude), 4326),
        Geography(srid=4326),
    )

    query = select(WeatherModel).where(
        and_(
            ST_DWithin(WeatherModel.location, point, radius_meters),
            WeatherModel.date >= start_date,
            WeatherModel.date <= end_date,
        )
    ).order_by(WeatherModel.date)

    # Execute query
    result = await db.execute(query)
    weather_data = result.scalars().all()

    # Convert to response format
    items = []
    for wd in weather_data:
        point = to_shape(wd.location)
        items.append(WeatherData(
            id=wd.id,
            location={"latitude": point.y, "longitude": point.x},
            date=wd.date,
            temperature_mean_c=wd.temperature_mean_c,
            temperature_min_c=wd.temperature_min_c,
            temperature_max_c=wd.temperature_max_c,
            precipitation_mm=wd.precipitation_mm,
            humidity_mean_percent=wd.humidity_mean_percent,
            soil_moisture_percent=wd.soil_moisture_percent,
            cloud_cover_percent=wd.cloud_cover_percent,
            wind_speed_kmh=wd.wind_speed_kmh,
            source=wd.source,
            data_quality=wd.data_quality,
            created_at=wd.created_at,
            updated_at=wd.updated_at,
        ))

    return WeatherList(items=items, total=len(items))


@router.post("/fetch", response_model=MessageResponse, status_code=202)
async def fetch_weather_data(
    request: WeatherFetchRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db_session),
) -> MessageResponse:
    """
    Trigger background task to fetch weather data from external API.
    Returns immediately with task ID.
    """

    # TODO: Implement background task for fetching from Open-Meteo
    # For now, return a placeholder response

    task_id = f"weather_{request.latitude}_{request.longitude}_{request.start_date}"

    logger.info(
        "Weather fetch requested",
        latitude=request.latitude,
        longitude=request.longitude,
        start_date=request.start_date,
        end_date=request.end_date
    )

    return MessageResponse(
        message="Weather fetch task queued",
        task_id=task_id
    )
