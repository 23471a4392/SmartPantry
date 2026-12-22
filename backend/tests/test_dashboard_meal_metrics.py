from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_dashboard_meal_metrics") as c:
        yield c


def test_dashboard_exposes_weekly_meal_metrics(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    res = client.get("/api/dashboard", headers={"Authorization": f"Bearer {tok}"})
    assert res.status_code == 200
    kpis = res.json()["kpis"]
    assert "planned_meals_this_week" in kpis
    assert "completed_meals_this_week" in kpis
    assert kpis["planned_meals_this_week"] >= kpis["completed_meals_this_week"]
