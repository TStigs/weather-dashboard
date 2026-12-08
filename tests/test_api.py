import pytest
from fastapi.testclient import TestClient
from backend.main import app

@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c

def test_health_check(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    json_data = response.json()
    assert json_data["status"] == "healthy"
    assert json_data["service"] == "weather-analytics-api"

def test_list_cities(client):
    response = client.get("/api/cities")
    assert response.status_code == 200
    data = response.json()
    assert "cities" in data
    assert len(data["cities"]) > 0
    city_keys = [c["key"] for c in data["cities"]]
    assert "vancouver" in city_keys
    assert "calgary" in city_keys

def test_get_city_years(client):
    response = client.get("/api/cities/vancouver/years")
    assert response.status_code == 200
    data = response.json()
    assert data["city"] == "vancouver"
    assert "years" in data
    assert len(data["years"]) > 0
    assert 2020 in data["years"]

def test_get_summary(client):
    response = client.get("/api/cities/vancouver/summary?target_year=2020&baseline_start=1980&baseline_end=2019")
    assert response.status_code == 200
    data = response.json()
    assert data["city"] == "vancouver"
    assert data["target_year"] == 2020
    assert "cards" in data
    assert "mean_temp" in data["cards"]
    assert "total_precip" in data["cards"]
    assert "sunshine" in data["cards"]
    assert "hot_days" in data["cards"]

def test_get_climatology(client):
    response = client.get("/api/cities/vancouver/climatology?target_year=2020&baseline_start=1980&baseline_end=2019")
    assert response.status_code == 200
    data = response.json()
    assert data["city"] == "vancouver"
    assert "data" in data
    assert len(data["data"]) >= 365
    first_pt = data["data"][0]
    assert "day_of_year" in first_pt
    assert "temp_climatology" in first_pt
    assert "precip_climatology" in first_pt

def test_get_anomalies(client):
    response = client.get("/api/cities/vancouver/anomalies?target_year=2020&baseline_start=1980&baseline_end=2019&window=30")
    assert response.status_code == 200
    data = response.json()
    assert data["city"] == "vancouver"
    assert "data" in data
    assert len(data["data"]) >= 365

def test_get_monthly_precipitation(client):
    response = client.get("/api/cities/vancouver/monthly-precipitation?target_year=2020&baseline_start=1980&baseline_end=2019")
    assert response.status_code == 200
    data = response.json()
    assert data["city"] == "vancouver"
    assert "data" in data
    assert len(data["data"]) == 12

def test_get_hot_days(client):
    response = client.get("/api/cities/vancouver/hot-days?threshold=25.0")
    assert response.status_code == 200
    data = response.json()
    assert data["city"] == "vancouver"
    assert "matrix" in data

def test_invalid_city(client):
    response = client.get("/api/cities/nonexistent_city/summary")
    assert response.status_code == 404
