"""iNaturalist API client with rate limiting and caching."""

import asyncio
from datetime import date
from typing import Optional, List, Dict, Any
from urllib.parse import urlencode

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class iNaturalistClient:
    """Client for iNaturalist API v1."""

    def __init__(self):
        self.base_url = str(settings.INATURALIST_API_URL)
        self.rate_limit = settings.INATURALIST_RATE_LIMIT_PER_MINUTE
        self._semaphore = asyncio.Semaphore(self.rate_limit)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    async def _make_request(self, endpoint: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Make rate-limited request to iNaturalist API."""
        async with self._semaphore:
            url = f"{self.base_url}/{endpoint}"

            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url, params=params)
                response.raise_for_status()
                return response.json()

    async def search_observations(
        self,
        taxon_name: str,
        bbox: tuple[float, float, float, float],  # (west, south, east, north)
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        quality_grade: str = "research",
        per_page: int = 200,
    ) -> List[Dict[str, Any]]:
        """
        Search for observations of a taxon within a bounding box.

        Args:
            taxon_name: Scientific or common name
            bbox: Bounding box as (west, south, east, north)
            start_date: Start date for observations
            end_date: End date for observations
            quality_grade: Quality grade filter (research, needs_id, casual)
            per_page: Results per page (max 200)

        Returns:
            List of observation dictionaries
        """
        params = {
            "taxon_name": taxon_name,
            "swlat": bbox[1],  # southwest latitude
            "swlng": bbox[0],  # southwest longitude
            "nelat": bbox[3],  # northeast latitude
            "nelng": bbox[2],  # northeast longitude
            "quality_grade": quality_grade,
            "per_page": min(per_page, 200),
            "order": "desc",
            "order_by": "observed_on",
        }

        if start_date:
            params["d1"] = start_date.isoformat()
        if end_date:
            params["d2"] = end_date.isoformat()

        try:
            logger.info(
                "Fetching iNaturalist observations",
                taxon=taxon_name,
                bbox=bbox,
                start_date=start_date,
                end_date=end_date
            )

            response = await self._make_request("observations", params)

            observations = response.get("results", [])
            total_results = response.get("total_results", 0)

            logger.info(
                "iNaturalist observations fetched",
                count=len(observations),
                total=total_results
            )

            return observations

        except httpx.HTTPError as e:
            logger.error("iNaturalist API error", error=str(e), taxon=taxon_name)
            raise

    async def get_taxa_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        """Get taxon information by name."""
        params = {"q": name, "per_page": 1}

        try:
            response = await self._make_request("taxa", params)
            results = response.get("results", [])

            if results:
                return results[0]

            return None

        except httpx.HTTPError as e:
            logger.error("iNaturalist taxa search error", error=str(e), name=name)
            return None

    @staticmethod
    def parse_observation(obs: Dict[str, Any]) -> Dict[str, Any]:
        """Parse iNaturalist observation into our format."""
        # Extract coordinates
        geojson = obs.get("geojson", {})
        coordinates = geojson.get("coordinates", [None, None])

        # Extract taxon info
        taxon = obs.get("taxon", {})

        return {
            "external_id": str(obs.get("id")),
            "source": "inaturalist",
            "scientific_name": taxon.get("name"),
            "common_name": taxon.get("preferred_common_name"),
            "latitude": coordinates[1] if len(coordinates) > 1 else None,
            "longitude": coordinates[0] if len(coordinates) > 0 else None,
            "observed_date": obs.get("observed_on"),
            "quality_grade": obs.get("quality_grade"),
            "coordinate_uncertainty_meters": obs.get("positional_accuracy"),
            "observer_name": obs.get("user", {}).get("login"),
            "photo_url": obs.get("photos", [{}])[0].get("url") if obs.get("photos") else None,
        }
