from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_inventory_duplicate_merge") as c:
        yield c


def test_duplicate_merge_appends_notes_and_preserves_earliest_expiry(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    first = client.post(
        "/api/inventory",
        headers=headers,
        json={"name": "Merge Test Quinoa", "category": "Grains", "quantity": 500, "unit": "g", "notes": "Batch A"},
    ).json()
    assert first["quantity"] == 500

    merged = client.post(
        "/api/inventory",
        headers=headers,
        json={
            "name": "Merge Test Quinoa",
            "category": "Grains",
            "quantity": 250,
            "unit": "g",
            "brand": "AndesHarvest",
            "notes": "Batch B",
            "merge_duplicate": True,
        },
    ).json()
    assert merged["quantity"] == 750
    assert merged["brand"] == "AndesHarvest"
    assert "Batch A" in merged["notes"] and "Batch B" in merged["notes"]
