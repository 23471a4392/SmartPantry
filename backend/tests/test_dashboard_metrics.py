from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_dashboard") as c:
        yield c


def test_dashboard_filters_and_low_stock_enrichment(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    all_dash = client.get("/api/dashboard?days=30&category=All", headers=headers).json()
    assert all_dash["kpis"]["total_ingredients"] >= 20
    assert len(all_dash["low_stock_alerts"]) >= 1
    first_low = all_dash["low_stock_alerts"][0]
    assert "suggested_restock_qty" in first_low
    assert first_low["suggested_restock_qty"] >= 1.0

    veg_dash = client.get("/api/dashboard?days=7&category=Vegetables", headers=headers).json()
    assert veg_dash["filters"]["category"] == "Vegetables"
    assert veg_dash["kpis"]["total_ingredients"] < all_dash["kpis"]["total_ingredients"]
