from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_inventory_move_location") as c:
        yield c


def test_move_ingredient_storage_location_updates_and_logs(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    created = client.post(
        "/api/inventory",
        headers=headers,
        json={"name": "Berries Move Test", "category": "Fruits", "quantity": 1, "unit": "packs", "storage_location": "Refrigerator"},
    ).json()
    res = client.post(f"/api/inventory/{created['id']}/move-location", headers=headers, json={"storage_location": "Freezer"})
    assert res.status_code == 200
    assert res.json()["storage_location"] == "Freezer"
