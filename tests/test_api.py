from fastapi.testclient import TestClient
from src.api.main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_companies_endpoint():
    response = client.get("/api/v1/companies")
    assert response.status_code == 200
    assert response.json()["count"] == 100


def test_screener_presets():
    response = client.get("/api/v1/screener/presets")
    assert response.status_code == 200
    assert response.json()["count"] == 6


def test_quality_compounder_preset():
    response = client.get(
        "/api/v1/screener/preset/quality_compounder"
    )
    assert response.status_code == 200
    assert response.json()["count"] > 0


def test_invalid_preset_returns_400():
    response = client.get(
        "/api/v1/screener/preset/not_a_preset"
    )
    assert response.status_code == 400


def test_custom_screener_without_filters_returns_400():
    response = client.get("/api/v1/screener")
    assert response.status_code == 400


def test_custom_screener_with_filters():
    response = client.get(
        "/api/v1/screener",
        params={"roe_min": 15, "opm_min": 15},
    )
    assert response.status_code == 200

    data = response.json()
    assert data["count"] > 0
    assert "roe_min" in data["filters"]
