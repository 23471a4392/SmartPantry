from datetime import date, timedelta
from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_meal_autofill") as c:
        yield c


def test_auto_fill_open_dinner_slots(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    future_mon = date.today() + timedelta(days=35 - date.today().weekday())
    res = client.post(f"/api/meal-plans/auto-fill?week_start={future_mon.isoformat()}&meal_slot=dinner", headers=headers)
    assert res.status_code == 200
    assert res.json()["added_count"] == 7

    # Running a second time should add 0 since all 7 slots are now occupied
    second = client.post(f"/api/meal-plans/auto-fill?week_start={future_mon.isoformat()}&meal_slot=dinner", headers=headers)
    assert second.status_code == 200
    assert second.json()["added_count"] == 0
