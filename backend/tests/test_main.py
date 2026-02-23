"""Tests for main application."""

import pytest
from fastapi.testclient import TestClient


def test_health_check(client: TestClient):
    """Test health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "version" in data


@pytest.mark.asyncio
async def test_health_check_async(async_client):
    """Test health check endpoint with async client."""
    response = await async_client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"


def test_prototype_page(client: TestClient):
    """Test prototype UI route."""
    response = client.get("/prototype")
    assert response.status_code == 200
    assert "Second Brain UX Prototype" in response.text
    assert "Knowledge Graph" in response.text
