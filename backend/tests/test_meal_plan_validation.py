from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_meal_plan_validation") as c:
        yield c


def test_meal_plan_requires_recipe_or_custom_meal_and_valid_slot(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    assert client.post(
        "/api/meal-plans",
        headers=headers,
        json={"plan_date": "2026-12-07", "meal_slot": "dinner", "custom_meal_name": "   ", "servings": 2},
    ).status_code == 422

    assert client.post(
        "/api/meal-plans",
        headers=headers,
        json={"plan_date": "2026-12-07", "meal_slot": "midnight", "custom_meal_name": "Snack", "servings": 2},
    ).status_code == 422

    ok = client.post(
        "/api/meal-plans",
        headers=headers,
        json={"plan_date": "2026-12-07", "meal_slot": "dinner", "custom_meal_name": "  Khichdi Bowl  ", "servings": 2},
    )
    assert ok.status_code == 201
    assert ok.json()["custom_meal_name"] == "Khichdi Bowl"
