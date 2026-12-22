from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_household_preferences") as c:
        yield c


def test_household_dietary_preferences_update(client: TestClient):
    tok = client.post(
        "/api/auth/login",
        json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"},
    ).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    res = client.patch(
        "/api/households/current",
        headers=headers,
        json={
            "dietary_preferences": ["Vegetarian", "Gluten-Free", "Zero-Waste"],
            "expiry_warning_days": 4,
        },
    )
    assert res.status_code == 200
    assert "updated" in res.json()["message"].lower()

    current = client.get("/api/households/current", headers=headers)
    assert current.status_code == 200
    hh = current.json()["household"]
    assert hh["dietary_preferences"] == ["Vegetarian", "Gluten-Free", "Zero-Waste"]
    assert hh["expiry_warning_days"] == 4
