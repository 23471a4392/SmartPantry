from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_inventory_low_stock") as c:
        yield c


def test_low_stock_filter_and_bulk_restock(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    client.post(
        "/api/inventory",
        headers=headers,
        json={"name": "Low Stock Saffron", "category": "Spices", "quantity": 1, "unit": "g", "min_quantity": 5},
    )

    low_res = client.get("/api/inventory?low_stock_only=true", headers=headers).json()
    assert low_res["total"] >= 1
    assert all(i["is_low_stock"] for i in low_res["items"])

    restock = client.post("/api/inventory/restock-low-to-grocery", headers=headers)
    assert restock.status_code == 200
    assert restock.json()["added_count"] >= 1
