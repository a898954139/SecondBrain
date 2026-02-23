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
    assert "Second Brain | 首頁" in response.text
    assert "知識圖譜" in response.text


def test_import_page(client: TestClient):
    """Test independent import page route."""
    import_response = client.get("/prototype/import")
    assert import_response.status_code == 200
    assert "Second Brain | Import" in import_response.text


def test_vault_page(client: TestClient):
    """Test vault visualization page route."""
    response = client.get("/prototype/vault")
    assert response.status_code == 200
    assert "Second Brain | Vault" in response.text
