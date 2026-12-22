from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_meal_toggle_complete") as c:
        yield c


def test_toggle_meal_plan_completion_endpoint(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    created = client.post(
        "/api/meal-plans",
        headers=headers,
        json={"plan_date": "2026-12-08", "meal_slot": "lunch", "custom_meal_name": "Toggle Soup", "servings": 2},
    ).json()
    assert created["completed"] is False

    t1 = client.post(f"/api/meal-plans/{created['id']}/toggle-complete", headers=headers)
    assert t1.status_code == 200
    assert t1.json()["completed"] is True

    t2 = client.post(f"/api/meal-plans/{created['id']}/toggle-complete", headers=headers)
    assert t2.status_code == 200
    assert t2.json()["completed"] is False
