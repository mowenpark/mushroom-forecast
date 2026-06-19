"""PostGIS spatial query utilities."""

from typing import List, Tuple, Optional

import numpy as np
from sqlalchemy import select, func, cast
from sqlalchemy.ext.asyncio import AsyncSession
from geoalchemy2 import Geography, Geometry
from geoalchemy2.functions import ST_MakePoint, ST_SetSRID, ST_DWithin, ST_Distance

from app.models.database.observation import Observation
from app.models.database.weather import WeatherData
from app.core.logging import get_logger

logger = get_logger(__name__)


def _as_geography(longitude: float, latitude: float):
    """Build a SRID-4326 geography point usable in ST_DWithin (meters)."""
    return cast(
        ST_SetSRID(ST_MakePoint(longitude, latitude), 4326),
        Geography(srid=4326),
    )


def _location_as_geometry(column):
    """Cast a Geography column to Geometry so ST_X / ST_Y work portably."""
    return cast(column, Geometry)


class SpatialQueryService:
    """Service for PostGIS spatial queries."""

    @staticmethod
    async def find_observations_in_bbox(
        db: AsyncSession,
        bbox: Tuple[float, float, float, float],  # (west, south, east, north)
        species_id: Optional[int] = None,
    ) -> List[Observation]:
        """
        Find observations within a bounding box.

        Args:
            db: Database session
            bbox: Bounding box coordinates
            species_id: Optional species filter

        Returns:
            List of observations
        """
        west, south, east, north = bbox

        loc_geom = _location_as_geometry(Observation.location)
        query = select(Observation).where(
            (func.ST_X(loc_geom) >= west)
            & (func.ST_X(loc_geom) <= east)
            & (func.ST_Y(loc_geom) >= south)
            & (func.ST_Y(loc_geom) <= north)
        )

        if species_id:
            query = query.where(Observation.species_id == species_id)

        result = await db.execute(query)
        return result.scalars().all()

    @staticmethod
    async def find_observations_near_point(
        db: AsyncSession,
        latitude: float,
        longitude: float,
        radius_meters: float,
        species_id: Optional[int] = None,
    ) -> List[Observation]:
        """
        Find observations within a radius of a point.

        Args:
            db: Database session
            latitude: Center point latitude
            longitude: Center point longitude
            radius_meters: Search radius in meters
            species_id: Optional species filter

        Returns:
            List of observations
        """
        point = _as_geography(longitude, latitude)

        query = select(Observation).where(
            ST_DWithin(Observation.location, point, radius_meters)
        )

        if species_id:
            query = query.where(Observation.species_id == species_id)

        result = await db.execute(query)
        return result.scalars().all()

    @staticmethod
    async def find_nearest_weather_data(
        db: AsyncSession,
        latitude: float,
        longitude: float,
        date_value: str,
        max_distance_meters: float = 50000,
    ) -> Optional[WeatherData]:
        """
        Find nearest weather data to a point and date.

        Args:
            db: Database session
            latitude: Target latitude
            longitude: Target longitude
            date_value: Target date
            max_distance_meters: Maximum search distance

        Returns:
            Nearest weather data or None
        """
        point = _as_geography(longitude, latitude)

        query = select(
            WeatherData,
            ST_Distance(WeatherData.location, point).label("distance"),
        ).where(
            (WeatherData.date == date_value)
            & (ST_DWithin(WeatherData.location, point, max_distance_meters))
        ).order_by("distance").limit(1)

        result = await db.execute(query)
        row = result.first()

        return row[0] if row else None

    @staticmethod
    def generate_grid_points(
        bbox: Tuple[float, float, float, float],
        resolution_meters: int = 1000,
    ) -> List[Tuple[float, float]]:
        """
        Generate a grid of points within a bounding box.

        Args:
            bbox: Bounding box (west, south, east, north)
            resolution_meters: Distance between grid points

        Returns:
            List of (latitude, longitude) tuples
        """
        west, south, east, north = bbox

        # Approximate conversion: 1 degree ≈ 111km
        # This is a simplification; actual distance varies with latitude
        resolution_degrees = resolution_meters / 111000.0

        # Generate grid
        lats = []
        lat = south
        while lat <= north:
            lats.append(lat)
            lat += resolution_degrees

        lons = []
        lon = west
        while lon <= east:
            lons.append(lon)
            # Adjust longitude resolution for latitude
            lat_avg = (south + north) / 2
            lon_adjustment = resolution_degrees / abs(np.cos(np.radians(lat_avg)))
            lon += lon_adjustment

        # Create grid points
        grid_points = []
        for lat in lats:
            for lon in lons:
                if west <= lon <= east and south <= lat <= north:
                    grid_points.append((lat, lon))

        logger.info(
            "Generated grid",
            bbox=bbox,
            resolution_meters=resolution_meters,
            num_points=len(grid_points)
        )

        return grid_points
