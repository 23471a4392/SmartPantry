from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_activity_filters") as c:
        yield c


from datetime import date


def test_activity_log_filters_by_event_type_date_and_search(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    client.post(
        "/api/inventory",
        headers=headers,
        json={"name": "Filter Audit Matcha", "category": "Beverages", "quantity": 1, "unit": "packs"},
    )
    today_iso = date.today().isoformat()
    res = client.get(
        f"/api/activity?event_type=ingredient_added&search=Matcha&date_from={today_iso}&date_to={today_iso}",
        headers=headers,
    )
    assert res.status_code == 200
    logs = res.json()["logs"]
    assert len(logs) >= 1
    assert all(log["event_type"] == "ingredient_added" and "Matcha" in log["summary"] for log in logs)
