"""Observation API endpoints."""

import math
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy import select, func, and_, or_, cast
from sqlalchemy.ext.asyncio import AsyncSession
from geoalchemy2 import Geometry
from geoalchemy2.shape import to_shape

from app.api.deps import get_db_session
from app.models.database.observation import Observation as ObservationModel, ObservationSource
from app.models.database.species import Species as SpeciesModel
from app.schemas.observation import (
    Observation,
    ObservationList,
    ObservationWithSpecies,
    ObservationQuery,
    ObservationFetchRequest,
    Point
)
from app.schemas.common import MessageResponse
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter()


@router.get("/", response_model=ObservationList)
async def list_observations(
    species_id: Optional[int] = Query(None, gt=0),
    species_name: Optional[str] = Query(None, min_length=1),
    bbox: Optional[str] = Query(None, description="Bounding box: west,south,east,north"),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    source: Optional[str] = Query(None, pattern="^(inaturalist|gbif|manual)$"),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
    db: AsyncSession = Depends(get_db_session),
) -> ObservationList:
    """List observations with filtering and pagination."""

    # Build query with join to species
    query = select(
        ObservationModel,
        SpeciesModel.scientific_name,
        SpeciesModel.common_name
    ).join(SpeciesModel, ObservationModel.species_id == SpeciesModel.id)

    # Apply filters
    filters = []

    if species_id:
        filters.append(ObservationModel.species_id == species_id)

    if species_name:
        search_term = f"%{species_name}%"
        filters.append(
            or_(
                SpeciesModel.scientific_name.ilike(search_term),
                SpeciesModel.common_name.ilike(search_term)
            )
        )

    if bbox:
        try:
            west, south, east, north = [float(x) for x in bbox.split(",")]
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid bounding box format")
        # location is a Geography column; cast to Geometry so ST_X/ST_Y
        # work portably across PostGIS versions.
        loc_geom = cast(ObservationModel.location, Geometry)
        filters.append(
            and_(
                func.ST_X(loc_geom) >= west,
                func.ST_X(loc_geom) <= east,
                func.ST_Y(loc_geom) >= south,
                func.ST_Y(loc_geom) <= north,
            )
        )

    if start_date:
        filters.append(ObservationModel.observed_date >= start_date)

    if end_date:
        filters.append(ObservationModel.observed_date <= end_date)

    if source:
        # Stored enum values use uppercase names (INATURALIST/GBIF/MANUAL).
        # Convert the lowercase query value to the enum member before comparing.
        filters.append(ObservationModel.source == ObservationSource(source))

    if filters:
        query = query.where(and_(*filters))

    # Count total
    count_query = select(func.count()).select_from(
        query.subquery()
    )
    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    # Apply pagination
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)

    # Execute query
    result = await db.execute(query)
    rows = result.all()

    # Build response
    items = []
    for obs, scientific_name, common_name in rows:
        # Extract coordinates from geometry
        point = to_shape(obs.location)

        obs_dict = {
            "id": obs.id,
            "species_id": obs.species_id,
            "location": Point(latitude=point.y, longitude=point.x),
            "observed_date": obs.observed_date,
            "source": obs.source.value if isinstance(obs.source, ObservationSource) else obs.source,
            "external_id": obs.external_id,
            "coordinate_uncertainty_meters": obs.coordinate_uncertainty_meters,
            "quality_grade": obs.quality_grade,
            "observer_name": obs.observer_name,
            "photo_url": obs.photo_url,
            "notes": obs.notes,
            "created_at": obs.created_at,
            "updated_at": obs.updated_at,
            "species_scientific_name": scientific_name,
            "species_common_name": common_name,
        }
        items.append(ObservationWithSpecies(**obs_dict))

    return ObservationList(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        pages=math.ceil(total / page_size) if total > 0 else 0,
    )


@router.get("/{observation_id}", response_model=Observation)
async def get_observation(
    observation_id: int,
    db: AsyncSession = Depends(get_db_session),
) -> Observation:
    """Get a specific observation by ID."""

    query = select(ObservationModel).where(ObservationModel.id == observation_id)
    result = await db.execute(query)
    obs = result.scalar_one_or_none()

    if not obs:
        raise HTTPException(status_code=404, detail="Observation not found")

    # Extract coordinates
    point = to_shape(obs.location)

    return Observation(
        id=obs.id,
        species_id=obs.species_id,
        location=Point(latitude=point.y, longitude=point.x),
        observed_date=obs.observed_date,
        source=obs.source.value if isinstance(obs.source, ObservationSource) else obs.source,
        external_id=obs.external_id,
        coordinate_uncertainty_meters=obs.coordinate_uncertainty_meters,
        quality_grade=obs.quality_grade,
        observer_name=obs.observer_name,
        photo_url=obs.photo_url,
        notes=obs.notes,
        created_at=obs.created_at,
        updated_at=obs.updated_at,
    )


@router.post("/fetch", response_model=MessageResponse, status_code=202)
async def fetch_observations(
    request: ObservationFetchRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db_session),
) -> MessageResponse:
    """
    Trigger background task to fetch observations from external APIs.
    Returns immediately with task ID.
    """

    # TODO: Implement background task for fetching from iNaturalist and GBIF
    # For now, return a placeholder response

    task_id = f"fetch_{request.species_name}_{request.start_date or 'all'}"

    logger.info(
        "Observation fetch requested",
        species=request.species_name,
        bbox=request.bbox,
        sources=request.sources
    )

    return MessageResponse(
        message="Observation fetch task queued",
        task_id=task_id
    )
