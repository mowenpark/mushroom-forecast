"""Heatmap generation service for predictions."""

from typing import List, Dict, Any, Tuple
from datetime import datetime
import numpy as np

from app.core.logging import get_logger
from app.services.geospatial.spatial_queries import SpatialQueryService

logger = get_logger(__name__)


class HeatmapService:
    """Service for generating prediction heatmaps."""

    @staticmethod
    def create_probability_heatmap(
        predictions: List[Dict[str, float]],
        resolution_meters: int = 1000,
    ) -> Dict[str, Any]:
        """
        Create a heatmap from probability predictions.

        Args:
            predictions: List of {lat, lon, probability} dictionaries
            resolution_meters: Grid resolution

        Returns:
            Heatmap data structure
        """
        if not predictions:
            return {
                "grid": [],
                "bounds": {},
                "resolution_meters": resolution_meters,
                "statistics": {
                    "min_probability": 0.0,
                    "max_probability": 0.0,
                    "mean_probability": 0.0,
                }
            }

        # Extract probabilities
        probabilities = [p["probability"] for p in predictions]

        # Calculate statistics
        stats = {
            "min_probability": float(np.min(probabilities)),
            "max_probability": float(np.max(probabilities)),
            "mean_probability": float(np.mean(probabilities)),
            "std_probability": float(np.std(probabilities)),
        }

        # Calculate bounds
        lats = [p["lat"] for p in predictions]
        lons = [p["lon"] for p in predictions]

        bounds = {
            "north": max(lats),
            "south": min(lats),
            "east": max(lons),
            "west": min(lons),
        }

        # Filter out low-probability points for efficiency (optional)
        # Keep points with probability > 0.1 or top 80% of points
        threshold = max(0.1, stats["mean_probability"] - stats["std_probability"])
        filtered_grid = [
            p for p in predictions
            if p["probability"] >= threshold
        ]

        logger.info(
            "Heatmap created",
            total_points=len(predictions),
            filtered_points=len(filtered_grid),
            threshold=threshold
        )

        return {
            "grid": filtered_grid,
            "bounds": bounds,
            "resolution_meters": resolution_meters,
            "statistics": stats,
        }

    @staticmethod
    def interpolate_probabilities(
        known_points: List[Dict[str, float]],
        query_points: List[Tuple[float, float]],
        power: float = 2.0,
    ) -> List[Dict[str, float]]:
        """
        Interpolate probabilities for query points using Inverse Distance Weighting (IDW).

        Args:
            known_points: Points with known probabilities {lat, lon, probability}
            query_points: Points to interpolate (lat, lon)
            power: Power parameter for IDW (higher = more weight to nearby points)

        Returns:
            List of interpolated predictions
        """
        if not known_points:
            return [{"lat": lat, "lon": lon, "probability": 0.0} for lat, lon in query_points]

        # Convert to numpy arrays for efficiency
        known_coords = np.array([[p["lat"], p["lon"]] for p in known_points])
        known_probs = np.array([p["probability"] for p in known_points])

        interpolated = []

        for query_lat, query_lon in query_points:
            # Calculate distances from query point to all known points
            distances = np.sqrt(
                (known_coords[:, 0] - query_lat) ** 2 +
                (known_coords[:, 1] - query_lon) ** 2
            )

            # Handle case where query point coincides with a known point
            if np.min(distances) < 1e-10:
                idx = np.argmin(distances)
                probability = float(known_probs[idx])
            else:
                # IDW interpolation
                weights = 1.0 / (distances ** power)
                probability = float(np.sum(weights * known_probs) / np.sum(weights))

            interpolated.append({
                "lat": query_lat,
                "lon": query_lon,
                "probability": min(max(probability, 0.0), 1.0)  # Clamp to [0, 1]
            })

        return interpolated

    @staticmethod
    def smooth_heatmap(
        grid_data: List[Dict[str, float]],
        kernel_size: int = 3,
    ) -> List[Dict[str, float]]:
        """
        Apply smoothing to heatmap data using a simple averaging kernel.

        Args:
            grid_data: Grid points with probabilities
            kernel_size: Size of smoothing kernel

        Returns:
            Smoothed grid data
        """
        # TODO: Implement proper 2D smoothing
        # For now, return original data
        logger.debug("Heatmap smoothing requested", kernel_size=kernel_size)
        return grid_data

    @staticmethod
    def create_contour_levels(
        min_prob: float,
        max_prob: float,
        num_levels: int = 5,
    ) -> List[float]:
        """
        Generate contour levels for visualization.

        Args:
            min_prob: Minimum probability
            max_prob: Maximum probability
            num_levels: Number of contour levels

        Returns:
            List of contour level values
        """
        if max_prob <= min_prob:
            return [min_prob]

        return list(np.linspace(min_prob, max_prob, num_levels))
