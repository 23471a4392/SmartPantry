from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_household_bounds") as c:
        yield c


def test_household_threshold_and_warning_days_bounds(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    assert client.patch("/api/households/current", headers=headers, json={"low_stock_threshold": -0.5}).status_code == 422
    assert client.patch("/api/households/current", headers=headers, json={"low_stock_threshold": 5000.0}).status_code == 422
    assert client.patch("/api/households/current", headers=headers, json={"expiry_warning_days": 0}).status_code == 422
    assert client.patch("/api/households/current", headers=headers, json={"expiry_warning_days": 90}).status_code == 422

    ok = client.patch(
        "/api/households/current",
        headers=headers,
        json={"low_stock_threshold": 2.5, "expiry_warning_days": 5},
    )
    assert ok.status_code == 200
