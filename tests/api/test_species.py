"""Tests for species endpoints."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession


def test_health_check(client: TestClient):
    """Test health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert "version" in data


def test_list_species_empty(client: TestClient):
    """Test listing species when database is empty."""
    response = client.get("/api/v1/species/")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 0
    assert data["items"] == []


@pytest.mark.asyncio
async def test_create_species(client: TestClient, db_session: AsyncSession):
    """Test creating a new species."""
    species_data = {
        "scientific_name": "Boletus edulis",
        "common_name": "King Bolete",
        "edibility_rating": 5,
        "habitat_preferences": "Coniferous forests",
        "fruiting_season": "Summer-Fall",
    }

    response = client.post("/api/v1/species/", json=species_data)
    assert response.status_code == 201
    data = response.json()
    assert data["scientific_name"] == species_data["scientific_name"]
    assert data["common_name"] == species_data["common_name"]
    assert "id" in data


@pytest.mark.asyncio
async def test_get_species(client: TestClient, sample_species):
    """Test getting a specific species."""
    response = client.get(f"/api/v1/species/{sample_species.id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == sample_species.id
    assert data["scientific_name"] == sample_species.scientific_name


@pytest.mark.asyncio
async def test_get_species_not_found(client: TestClient):
    """Test getting a non-existent species."""
    response = client.get("/api/v1/species/9999")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_list_species_with_filter(client: TestClient, sample_species):
    """Test listing species with search filter."""
    response = client.get("/api/v1/species/?search=chanterelle")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 1
    assert any(
        item["scientific_name"] == sample_species.scientific_name
        for item in data["items"]
    )
