"""PyTorch model for species distribution prediction."""

import torch
import torch.nn as nn
from typing import Dict, List, Tuple
import numpy as np

from app.core.logging import get_logger

logger = get_logger(__name__)


class SpeciesDistributionModel(nn.Module):
    """
    Neural network for predicting species occurrence probability.

    Input features:
    - latitude, longitude (normalized)
    - month (1-12, one-hot encoded)
    - temperature (mean, min, max)
    - precipitation
    - humidity
    - soil_moisture

    Output:
    - probability of species presence (0-1)
    """

    def __init__(
        self,
        input_size: int = 20,  # 2 coords + 12 months + 6 weather features
        hidden_sizes: List[int] = [64, 32, 16],
        dropout_rate: float = 0.3,
    ):
        super().__init__()

        layers = []
        prev_size = input_size

        # Build hidden layers with batch normalization and dropout
        for hidden_size in hidden_sizes:
            layers.extend([
                nn.Linear(prev_size, hidden_size),
                nn.BatchNorm1d(hidden_size),
                nn.ReLU(),
                nn.Dropout(dropout_rate),
            ])
            prev_size = hidden_size

        # Output layer with sigmoid activation
        layers.append(nn.Linear(prev_size, 1))
        layers.append(nn.Sigmoid())

        self.network = nn.Sequential(*layers)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """Forward pass through the network."""
        return self.network(x)


class ModelManager:
    """Manager for loading and running species distribution models."""

    def __init__(self, model_path: str, enable_gpu: bool = False):
        self.model_path = model_path
        self.device = torch.device("cuda" if enable_gpu and torch.cuda.is_available() else "cpu")
        self.model_cache: Dict[int, SpeciesDistributionModel] = {}

        logger.info("Model manager initialized", device=str(self.device))

    def load_model(self, species_id: int) -> SpeciesDistributionModel:
        """Load model for a specific species."""
        if species_id in self.model_cache:
            return self.model_cache[species_id]

        try:
            model = SpeciesDistributionModel()
            # TODO: Load trained weights from file
            # model.load_state_dict(torch.load(f"{self.model_path}/species_{species_id}.pt"))
            model = model.to(self.device)
            model.eval()

            self.model_cache[species_id] = model
            logger.info("Model loaded", species_id=species_id)

            return model

        except Exception as e:
            logger.error("Failed to load model", species_id=species_id, error=str(e))
            # Return untrained model as fallback
            model = SpeciesDistributionModel().to(self.device)
            model.eval()
            return model

    def predict_probability(
        self,
        model: SpeciesDistributionModel,
        features: np.ndarray,
    ) -> np.ndarray:
        """
        Predict occurrence probability for given features.

        Args:
            model: Trained species distribution model
            features: Feature array of shape (n_samples, n_features)

        Returns:
            Probability array of shape (n_samples,)
        """
        with torch.no_grad():
            features_tensor = torch.FloatTensor(features).to(self.device)
            probabilities = model(features_tensor)
            return probabilities.cpu().numpy().flatten()

    def predict_grid(
        self,
        species_id: int,
        grid_points: List[Tuple[float, float]],  # (lat, lon) pairs
        weather_features: Dict[str, float],
        month: int,
    ) -> List[Dict[str, float]]:
        """
        Predict probabilities for a grid of points.

        Args:
            species_id: Species to predict for
            grid_points: List of (latitude, longitude) tuples
            weather_features: Weather data (temp, precip, etc.)
            month: Month of year (1-12)

        Returns:
            List of dictionaries with lat, lon, and probability
        """
        model = self.load_model(species_id)

        # Prepare features for all grid points
        n_points = len(grid_points)
        features = np.zeros((n_points, 20))

        for i, (lat, lon) in enumerate(grid_points):
            # Normalize coordinates to [-1, 1]
            norm_lat = lat / 90.0
            norm_lon = lon / 180.0
            features[i, 0] = norm_lat
            features[i, 1] = norm_lon

            # One-hot encode month (positions 2-13)
            features[i, 1 + month] = 1.0

            # Add weather features (positions 14-19)
            features[i, 14] = weather_features.get("temperature_mean_c", 15.0) / 40.0  # Normalize
            features[i, 15] = weather_features.get("temperature_min_c", 10.0) / 40.0
            features[i, 16] = weather_features.get("temperature_max_c", 20.0) / 40.0
            features[i, 17] = weather_features.get("precipitation_mm", 50.0) / 200.0
            features[i, 18] = weather_features.get("humidity_mean_percent", 70.0) / 100.0
            features[i, 19] = weather_features.get("soil_moisture_percent", 30.0) / 100.0

        # Predict probabilities
        probabilities = self.predict_probability(model, features)

        # Format results
        results = []
        for i, (lat, lon) in enumerate(grid_points):
            results.append({
                "lat": lat,
                "lon": lon,
                "probability": float(probabilities[i])
            })

        return results

    def clear_cache(self):
        """Clear model cache to free memory."""
        self.model_cache.clear()
        logger.info("Model cache cleared")
