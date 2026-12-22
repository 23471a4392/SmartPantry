from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_household_isolation") as c:
        yield c


def test_household_data_is_strictly_isolated_between_users(client: TestClient):
    tok_a = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers_a = {"Authorization": f"Bearer {tok_a}"}

    item_a = client.post(
        "/api/inventory",
        headers=headers_a,
        json={"name": "HouseholdA Exclusive Saffron", "category": "Spices", "quantity": 1, "unit": "packs"},
    ).json()

    reg_b = client.post(
        "/api/auth/register",
        json={
            "email": "userb@smartpantry.local",
            "full_name": "Chef B",
            "password": "Password123!",
            "household_name": "Household B",
        },
    ).json()
    headers_b = {"Authorization": f"Bearer {reg_b['token']}"}

    inv_b = client.get("/api/inventory?search=HouseholdA Exclusive Saffron", headers=headers_b).json()
    assert inv_b["total"] == 0

    # Cross-household mutation is rejected with 404 (filtered by active household)
    assert client.delete(f"/api/inventory/{item_a['id']}", headers=headers_b).status_code == 404
    # Cross-household access via explicit household_id query param is rejected with 403
    assert client.get(f"/api/inventory?household_id={item_a['household_id']}", headers=headers_b).status_code == 403
