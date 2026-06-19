"""GBIF API client with rate limiting and caching."""

import asyncio
from datetime import date
from typing import Optional, List, Dict, Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class GBIFClient:
    """Client for GBIF API v1."""

    def __init__(self):
        self.base_url = str(settings.GBIF_API_URL)
        self.rate_limit = settings.GBIF_RATE_LIMIT_PER_MINUTE
        self._semaphore = asyncio.Semaphore(self.rate_limit)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    async def _make_request(self, endpoint: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Make rate-limited request to GBIF API."""
        async with self._semaphore:
            url = f"{self.base_url}/{endpoint}"

            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url, params=params)
                response.raise_for_status()
                return response.json()

    async def search_occurrences(
        self,
        scientific_name: str,
        bbox: tuple[float, float, float, float],  # (west, south, east, north)
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        limit: int = 300,
    ) -> List[Dict[str, Any]]:
        """
        Search for species occurrences within a bounding box.

        Args:
            scientific_name: Scientific name of species
            bbox: Bounding box as (west, south, east, north)
            start_date: Start date for occurrences
            end_date: End date for occurrences
            limit: Maximum results to return

        Returns:
            List of occurrence dictionaries
        """
        # GBIF uses a different bbox format
        geometry = f"POLYGON(({bbox[0]} {bbox[1]},{bbox[2]} {bbox[1]},{bbox[2]} {bbox[3]},{bbox[0]} {bbox[3]},{bbox[0]} {bbox[1]}))".replace(" ", "%20")

        params = {
            "scientificName": scientific_name,
            "geometry": geometry,
            "hasCoordinate": "true",
            "hasGeospatialIssue": "false",
            "limit": min(limit, 300),
        }

        if start_date:
            params["eventDate"] = f"{start_date.isoformat()},{end_date.isoformat() if end_date else ''}"

        try:
            logger.info(
                "Fetching GBIF occurrences",
                scientific_name=scientific_name,
                bbox=bbox,
                start_date=start_date,
                end_date=end_date
            )

            response = await self._make_request("occurrence/search", params)

            occurrences = response.get("results", [])
            count = response.get("count", 0)

            logger.info(
                "GBIF occurrences fetched",
                count=len(occurrences),
                total=count
            )

            return occurrences

        except httpx.HTTPError as e:
            logger.error("GBIF API error", error=str(e), scientific_name=scientific_name)
            raise

    async def get_species_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        """Get species information by name."""
        params = {"name": name, "limit": 1}

        try:
            response = await self._make_request("species/search", params)
            results = response.get("results", [])

            if results:
                return results[0]

            return None

        except httpx.HTTPError as e:
            logger.error("GBIF species search error", error=str(e), name=name)
            return None

    @staticmethod
    def parse_occurrence(occ: Dict[str, Any]) -> Dict[str, Any]:
        """Parse GBIF occurrence into our format."""
        return {
            "external_id": str(occ.get("key")),
            "source": "gbif",
            "scientific_name": occ.get("scientificName"),
            "common_name": occ.get("vernacularName"),
            "latitude": occ.get("decimalLatitude"),
            "longitude": occ.get("decimalLongitude"),
            "observed_date": occ.get("eventDate", "").split("T")[0] if occ.get("eventDate") else None,
            "quality_grade": "research" if occ.get("basisOfRecord") == "HUMAN_OBSERVATION" else "other",
            "coordinate_uncertainty_meters": occ.get("coordinateUncertaintyInMeters"),
            "observer_name": occ.get("recordedBy"),
            "photo_url": None,  # GBIF doesn't directly provide photo URLs in occurrence records
        }
