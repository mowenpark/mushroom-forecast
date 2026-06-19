"""Prediction API endpoints."""

from datetime import datetime, date

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db_session
from app.models.database.prediction import Prediction as PredictionModel
from app.models.database.species import Species as SpeciesModel
from app.schemas.prediction import (
    Prediction,
    PredictionWithSpecies,
    PredictionRequest,
    HeatmapResponse
)
from app.schemas.common import MessageResponse
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter()


@router.post("/generate", response_model=MessageResponse, status_code=202)
async def generate_prediction(
    request: PredictionRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db_session),
) -> MessageResponse:
    """
    Generate a prediction heatmap for a species in a region.
    Returns immediately with task ID. Use GET /predictions/{id} to retrieve result.
    """

    # Verify species exists
    query = select(SpeciesModel).where(SpeciesModel.id == request.species_id)
    result = await db.execute(query)
    species = result.scalar_one_or_none()

    if not species:
        raise HTTPException(status_code=404, detail="Species not found")

    # TODO: Implement background task for ML prediction generation
    # For now, return a placeholder response

    task_id = f"prediction_{request.species_id}_{datetime.utcnow().timestamp()}"

    logger.info(
        "Prediction generation requested",
        species_id=request.species_id,
        bbox=request.bbox,
        target_date=request.target_date
    )

    return MessageResponse(
        message="Prediction generation task queued",
        task_id=task_id
    )


@router.get("/{prediction_id}", response_model=PredictionWithSpecies)
async def get_prediction(
    prediction_id: int,
    db: AsyncSession = Depends(get_db_session),
) -> PredictionWithSpecies:
    """Get a specific prediction by ID."""

    query = select(
        PredictionModel,
        SpeciesModel.scientific_name,
        SpeciesModel.common_name
    ).join(SpeciesModel, PredictionModel.species_id == SpeciesModel.id).where(
        PredictionModel.id == prediction_id
    )

    result = await db.execute(query)
    row = result.one_or_none()

    if not row:
        raise HTTPException(status_code=404, detail="Prediction not found")

    pred, scientific_name, common_name = row

    # Check if prediction has expired
    if pred.expires_at and pred.expires_at < datetime.utcnow():
        logger.warning("Expired prediction accessed", prediction_id=prediction_id)

    return PredictionWithSpecies(
        id=pred.id,
        species_id=pred.species_id,
        bbox_north=pred.bbox_north,
        bbox_south=pred.bbox_south,
        bbox_east=pred.bbox_east,
        bbox_west=pred.bbox_west,
        prediction_date=pred.prediction_date,
        target_date=pred.target_date,
        grid_resolution_meters=pred.grid_resolution_meters,
        probability_grid=pred.probability_grid,
        weather_conditions=pred.weather_conditions,
        model_version=pred.model_version,
        confidence_score=pred.confidence_score,
        created_at=pred.created_at,
        expires_at=pred.expires_at,
        species_scientific_name=scientific_name,
        species_common_name=common_name,
    )


@router.get("/{prediction_id}/heatmap", response_model=HeatmapResponse)
async def get_prediction_heatmap(
    prediction_id: int,
    db: AsyncSession = Depends(get_db_session),
) -> HeatmapResponse:
    """Get prediction heatmap data in a format optimized for visualization."""

    query = select(
        PredictionModel,
        SpeciesModel.scientific_name,
        SpeciesModel.common_name
    ).join(SpeciesModel, PredictionModel.species_id == SpeciesModel.id).where(
        PredictionModel.id == prediction_id
    )

    result = await db.execute(query)
    row = result.one_or_none()

    if not row:
        raise HTTPException(status_code=404, detail="Prediction not found")

    pred, scientific_name, common_name = row

    # Format grid data for visualization
    grid_data = pred.probability_grid.get("grid", [])

    return HeatmapResponse(
        prediction_id=pred.id,
        species_id=pred.species_id,
        species_name=f"{common_name} ({scientific_name})",
        bbox={
            "north": pred.bbox_north,
            "south": pred.bbox_south,
            "east": pred.bbox_east,
            "west": pred.bbox_west,
        },
        grid=grid_data,
        created_at=pred.created_at,
        metadata={
            "grid_resolution_meters": pred.grid_resolution_meters,
            "model_version": pred.model_version,
            "confidence_score": pred.confidence_score,
            "target_date": pred.target_date.isoformat() if pred.target_date else None,
        }
    )


@router.get("/species/{species_id}", response_model=list[PredictionWithSpecies])
async def list_species_predictions(
    species_id: int,
    limit: int = 10,
    db: AsyncSession = Depends(get_db_session),
) -> list[PredictionWithSpecies]:
    """List recent predictions for a specific species."""

    query = select(
        PredictionModel,
        SpeciesModel.scientific_name,
        SpeciesModel.common_name
    ).join(SpeciesModel, PredictionModel.species_id == SpeciesModel.id).where(
        PredictionModel.species_id == species_id
    ).order_by(PredictionModel.created_at.desc()).limit(limit)

    result = await db.execute(query)
    rows = result.all()

    predictions = []
    for pred, scientific_name, common_name in rows:
        predictions.append(PredictionWithSpecies(
            id=pred.id,
            species_id=pred.species_id,
            bbox_north=pred.bbox_north,
            bbox_south=pred.bbox_south,
            bbox_east=pred.bbox_east,
            bbox_west=pred.bbox_west,
            prediction_date=pred.prediction_date,
            target_date=pred.target_date,
            grid_resolution_meters=pred.grid_resolution_meters,
            probability_grid=pred.probability_grid,
            weather_conditions=pred.weather_conditions,
            model_version=pred.model_version,
            confidence_score=pred.confidence_score,
            created_at=pred.created_at,
            expires_at=pred.expires_at,
            species_scientific_name=scientific_name,
            species_common_name=common_name,
        ))

    return predictions
