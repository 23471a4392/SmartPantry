from datetime import date, timedelta
from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_meal_planner_ops") as c:
        yield c


def test_copy_day_and_clear_week(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    future_mon = date.today() + timedelta(days=21 - date.today().weekday())
    future_tue = future_mon + timedelta(days=1)

    client.post(
        "/api/meal-plans",
        headers=headers,
        json={"plan_date": future_mon.isoformat(), "meal_slot": "lunch", "custom_meal_name": "Leftover Bowl", "servings": 2},
    )

    copy_res = client.post(
        f"/api/meal-plans/copy-day?source_date={future_mon.isoformat()}&target_date={future_tue.isoformat()}",
        headers=headers,
    )
    assert copy_res.status_code == 200
    assert copy_res.json()["copied_count"] == 1

    clear_res = client.delete(f"/api/meal-plans/clear-week?week_start={future_mon.isoformat()}", headers=headers)
    assert clear_res.status_code == 200
    assert clear_res.json()["cleared_count"] == 2
