from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_inventory_date_validation") as c:
        yield c


def test_inventory_rejects_expiry_before_purchase_and_blank_name(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    bad_dates = client.post(
        "/api/inventory",
        headers=headers,
        json={
            "name": "Fresh Spinach",
            "category": "Vegetables",
            "quantity": 2,
            "unit": "bunch",
            "purchase_date": "2026-12-10",
            "expiry_date": "2026-12-05",
        },
    )
    assert bad_dates.status_code == 422

    blank_name = client.post(
        "/api/inventory",
        headers=headers,
        json={"name": "   ", "category": "Vegetables", "quantity": 1, "unit": "pcs"},
    )
    assert blank_name.status_code == 422

    ok = client.post(
        "/api/inventory",
        headers=headers,
        json={
            "name": "  Basil Leaves  ",
            "category": "Vegetables",
            "quantity": 1,
            "unit": "bunch",
            "purchase_date": "2026-12-01",
            "expiry_date": "2026-12-08",
        },
    )
    assert ok.status_code == 201
    assert ok.json()["name"] == "Basil Leaves"
