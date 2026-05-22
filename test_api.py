import pytest
from fastapi.testclient import TestClient
import os
import sys
sys.path.append('.')

from main import app

client = TestClient(app)

def test_root():
    response = client.get("/")
    assert response.status_code == 200
    assert "endpoints" in response.json()

def test_health():
    response = client.get("/health")
    assert response.status_code == 200

def test_get_counterparty_not_found():
    response = client.get("/counterparty/999999999999")
    assert response.status_code == 404
    assert "Counterparty not found" in response.json()["detail"]

def test_get_counterparty_invalid_id():
    response = client.get("/counterparty/invalid")
    assert response.status_code == 404

def test_search_empty_query():
    response = client.get("/search?q=")
    assert response.status_code == 422

def test_search_with_query():
    response = client.get("/search?q=магазин")
    assert response.status_code == 200
    data = response.json()
    assert "results" in data
    assert "total" in data
    assert "page" in data

def test_search_with_filters():
    response = client.get("/search?q=оплата&date_from=2024-01-01&amount_min=1000&limit=10&page=1")
    assert response.status_code == 200

def test_search_pagination():
    response1 = client.get("/search?q=перевод&page=1&limit=5")
    response2 = client.get("/search?q=перевод&page=2&limit=5")
    assert response1.status_code == 200
    assert response2.status_code == 200

def test_anomalies_not_found():
    response = client.get("/counterparty/999999999999/anomalies")
    assert response.status_code == 404

def test_anomalies_invalid_id():
    response = client.get("/counterparty/invalid/anomalies")
    assert response.status_code == 404

def test_counterparty_response_structure():
    response = client.get("/counterparty/123456789012")
    if response.status_code == 200:
        data = response.json()
        assert "counterparty_id" in data
        assert "total_volume_sent" in data
        assert "total_volume_received" in data
        assert "transaction_count" in data
        assert "top_3_partners" in data
        assert "monthly_breakdown" in data