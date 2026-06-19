"""Species API endpoints."""

from typing import Optional
import math

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db_session
from app.models.database.species import Species as SpeciesModel
from app.schemas.species import Species, SpeciesList, SpeciesCreate, SpeciesUpdate
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter()


@router.get("/", response_model=SpeciesList)
async def list_species(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
    search: Optional[str] = Query(None, min_length=1),
    edibility_min: Optional[int] = Query(None, ge=1, le=5),
    db: AsyncSession = Depends(get_db_session),
) -> SpeciesList:
    """List all mushroom species with pagination and filtering."""

    # Build query
    query = select(SpeciesModel)

    # Apply filters
    if search:
        search_term = f"%{search}%"
        query = query.where(
            (SpeciesModel.scientific_name.ilike(search_term)) |
            (SpeciesModel.common_name.ilike(search_term))
        )

    if edibility_min is not None:
        query = query.where(SpeciesModel.edibility_rating >= edibility_min)

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    # Apply pagination
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)

    # Execute query
    result = await db.execute(query)
    species = result.scalars().all()

    return SpeciesList(
        items=[Species.model_validate(s) for s in species],
        total=total,
        page=page,
        page_size=page_size,
        pages=math.ceil(total / page_size) if total > 0 else 0,
    )


@router.get("/{species_id}", response_model=Species)
async def get_species(
    species_id: int,
    db: AsyncSession = Depends(get_db_session),
) -> Species:
    """Get a specific species by ID."""

    query = select(SpeciesModel).where(SpeciesModel.id == species_id)
    result = await db.execute(query)
    species = result.scalar_one_or_none()

    if not species:
        raise HTTPException(status_code=404, detail="Species not found")

    return Species.model_validate(species)


@router.post("/", response_model=Species, status_code=201)
async def create_species(
    species_data: SpeciesCreate,
    db: AsyncSession = Depends(get_db_session),
) -> Species:
    """Create a new species."""

    # Check if species already exists
    query = select(SpeciesModel).where(
        SpeciesModel.scientific_name == species_data.scientific_name
    )
    result = await db.execute(query)
    existing = result.scalar_one_or_none()

    if existing:
        raise HTTPException(
            status_code=400,
            detail=f"Species '{species_data.scientific_name}' already exists"
        )

    # Create new species
    species = SpeciesModel(**species_data.model_dump())
    db.add(species)
    await db.commit()
    await db.refresh(species)

    logger.info("Species created", species_id=species.id, scientific_name=species.scientific_name)

    return Species.model_validate(species)


@router.patch("/{species_id}", response_model=Species)
async def update_species(
    species_id: int,
    species_data: SpeciesUpdate,
    db: AsyncSession = Depends(get_db_session),
) -> Species:
    """Update a species."""

    query = select(SpeciesModel).where(SpeciesModel.id == species_id)
    result = await db.execute(query)
    species = result.scalar_one_or_none()

    if not species:
        raise HTTPException(status_code=404, detail="Species not found")

    # Update fields
    update_data = species_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(species, field, value)

    await db.commit()
    await db.refresh(species)

    logger.info("Species updated", species_id=species.id)

    return Species.model_validate(species)


@router.delete("/{species_id}", status_code=204)
async def delete_species(
    species_id: int,
    db: AsyncSession = Depends(get_db_session),
) -> None:
    """Delete a species."""

    query = select(SpeciesModel).where(SpeciesModel.id == species_id)
    result = await db.execute(query)
    species = result.scalar_one_or_none()

    if not species:
        raise HTTPException(status_code=404, detail="Species not found")

    await db.delete(species)
    await db.commit()

    logger.info("Species deleted", species_id=species_id)
