from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_meal_week_summary") as c:
        yield c


def test_meal_planner_week_summary(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    res = client.get("/api/meal-plans/week-summary", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert data["total_meals"] >= 4
    assert data["total_servings"] >= 8
    assert data["estimated_total_minutes"] > 0
