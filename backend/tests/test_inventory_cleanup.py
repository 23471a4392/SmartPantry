from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_inventory_cleanup") as c:
        yield c


def test_cleanup_empty_removes_zero_qty_consumed_records(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    created = client.post(
        "/api/inventory",
        headers=headers,
        json={"name": "Depleted Cleanup Milk", "category": "Dairy", "quantity": 1, "unit": "l"},
    ).json()
    client.post(f"/api/inventory/{created['id']}/adjust", headers=headers, json={"delta": -1})

    res = client.post("/api/inventory/cleanup-empty", headers=headers)
    assert res.status_code == 200
    assert res.json()["removed_count"] >= 1
