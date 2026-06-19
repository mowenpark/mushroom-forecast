"""Feature engineering utilities for ML models."""

import numpy as np
from datetime import datetime
from typing import List, Dict, Any


def normalize_coordinates(latitude: float, longitude: float) -> tuple[float, float]:
    """
    Normalize coordinates to [-1, 1] range.

    Args:
        latitude: Latitude in degrees (-90 to 90)
        longitude: Longitude in degrees (-180 to 180)

    Returns:
        Tuple of (normalized_lat, normalized_lon)
    """
    norm_lat = latitude / 90.0
    norm_lon = longitude / 180.0
    return norm_lat, norm_lon


def encode_month(date_value: datetime) -> np.ndarray:
    """
    One-hot encode month from date.

    Args:
        date_value: Date to extract month from

    Returns:
        One-hot encoded month array of length 12
    """
    month_encoding = np.zeros(12)
    month_encoding[date_value.month - 1] = 1.0
    return month_encoding


def encode_season(date_value: datetime, hemisphere: str = "north") -> int:
    """
    Encode season from date.

    Args:
        date_value: Date to extract season from
        hemisphere: 'north' or 'south'

    Returns:
        Season encoding (0-3: spring, summer, fall, winter)
    """
    month = date_value.month

    if hemisphere == "north":
        if month in [3, 4, 5]:
            return 0  # Spring
        elif month in [6, 7, 8]:
            return 1  # Summer
        elif month in [9, 10, 11]:
            return 2  # Fall
        else:
            return 3  # Winter
    else:  # Southern hemisphere
        if month in [9, 10, 11]:
            return 0  # Spring
        elif month in [12, 1, 2]:
            return 1  # Summer
        elif month in [3, 4, 5]:
            return 2  # Fall
        else:
            return 3  # Winter


def normalize_weather_features(weather_data: Dict[str, float]) -> np.ndarray:
    """
    Normalize weather features to [0, 1] range.

    Args:
        weather_data: Dictionary with weather measurements

    Returns:
        Normalized feature array
    """
    features = np.zeros(6)

    # Temperature features (normalize assuming -20°C to 40°C range)
    temp_mean = weather_data.get("temperature_mean_c", 15.0)
    temp_min = weather_data.get("temperature_min_c", 10.0)
    temp_max = weather_data.get("temperature_max_c", 20.0)

    features[0] = (temp_mean + 20) / 60.0
    features[1] = (temp_min + 20) / 60.0
    features[2] = (temp_max + 20) / 60.0

    # Precipitation (normalize assuming 0-200mm range)
    precip = weather_data.get("precipitation_mm", 0.0)
    features[3] = min(precip / 200.0, 1.0)

    # Humidity (already in percentage)
    humidity = weather_data.get("humidity_mean_percent", 70.0)
    features[4] = humidity / 100.0

    # Soil moisture (already in percentage)
    soil_moisture = weather_data.get("soil_moisture_percent", 30.0)
    features[5] = soil_moisture / 100.0

    return features


def create_feature_vector(
    latitude: float,
    longitude: float,
    date_value: datetime,
    weather_data: Dict[str, float],
) -> np.ndarray:
    """
    Create complete feature vector for model input.

    Args:
        latitude: Latitude
        longitude: Longitude
        date_value: Date of observation/prediction
        weather_data: Weather measurements

    Returns:
        Feature vector of length 20
    """
    features = np.zeros(20)

    # Coordinates (2 features)
    norm_lat, norm_lon = normalize_coordinates(latitude, longitude)
    features[0] = norm_lat
    features[1] = norm_lon

    # Month one-hot encoding (12 features)
    month_encoding = encode_month(date_value)
    features[2:14] = month_encoding

    # Weather features (6 features)
    weather_features = normalize_weather_features(weather_data)
    features[14:20] = weather_features

    return features


def calculate_weather_suitability_score(
    weather_data: Dict[str, float],
    species_preferences: Dict[str, Any],
) -> float:
    """
    Calculate a suitability score based on weather conditions and species preferences.

    Args:
        weather_data: Current weather conditions
        species_preferences: Species habitat preferences

    Returns:
        Suitability score (0-1)
    """
    # TODO: Implement species-specific preferences
    # For now, use general mushroom-friendly conditions

    score = 0.0
    factors = 0

    # Temperature preference (10-25°C is generally good for mushrooms)
    temp = weather_data.get("temperature_mean_c", 15.0)
    if 10 <= temp <= 25:
        score += 1.0
        factors += 1
    elif 5 <= temp < 10 or 25 < temp <= 30:
        score += 0.5
        factors += 1
    else:
        factors += 1

    # Precipitation (mushrooms like moisture)
    precip = weather_data.get("precipitation_mm", 0.0)
    if precip > 10:
        score += 1.0
        factors += 1
    elif precip > 5:
        score += 0.7
        factors += 1
    elif precip > 0:
        score += 0.3
        factors += 1
    else:
        factors += 1

    # Humidity (prefer high humidity)
    humidity = weather_data.get("humidity_mean_percent", 50.0)
    if humidity > 75:
        score += 1.0
        factors += 1
    elif humidity > 60:
        score += 0.7
        factors += 1
    else:
        score += 0.3
        factors += 1

    # Soil moisture
    soil_moisture = weather_data.get("soil_moisture_percent", 20.0)
    if soil_moisture > 30:
        score += 1.0
        factors += 1
    elif soil_moisture > 20:
        score += 0.6
        factors += 1
    else:
        factors += 1

    return score / factors if factors > 0 else 0.0
