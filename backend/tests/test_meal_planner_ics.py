from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_meal_planner_ics") as c:
        yield c


def test_export_meal_plan_as_ics_calendar(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    client.post(
        "/api/meal-plans",
        headers=headers,
        json={"plan_date": "2026-12-08", "meal_slot": "dinner", "custom_meal_name": "ICS Curry", "servings": 2},
    )
    res = client.get("/api/meal-plans/export/ics?week_start=2026-12-07", headers=headers)
    assert res.status_code == 200
    assert "BEGIN:VCALENDAR" in res.text
    assert "SUMMARY:Dinner: ICS Curry (2 servings)" in res.text
