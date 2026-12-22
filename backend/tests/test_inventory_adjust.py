from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_inventory_adjust") as c:
        yield c


def test_inventory_atomic_quantity_adjust_endpoint(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    created = client.post(
        "/api/inventory",
        headers=headers,
        json={"name": "Adjust Test Eggs", "category": "Dairy", "quantity": 6, "unit": "pcs"},
    ).json()
    item_id = created["id"]

    dec = client.post(f"/api/inventory/{item_id}/adjust", headers=headers, json={"delta": -2, "reason": "Breakfast"})
    assert dec.status_code == 200
    assert dec.json()["quantity"] == 4

    inc = client.post(f"/api/inventory/{item_id}/adjust", headers=headers, json={"delta": 3})
    assert inc.status_code == 200
    assert inc.json()["quantity"] == 7

    zero = client.post(f"/api/inventory/{item_id}/adjust", headers=headers, json={"delta": -20})
    assert zero.status_code == 200
    assert zero.json()["quantity"] == 0
    assert zero.json()["status"] == "consumed"
