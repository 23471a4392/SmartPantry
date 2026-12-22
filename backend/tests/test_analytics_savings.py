from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_analytics_savings") as c:
        yield c


def test_analytics_returns_estimated_savings_and_tip(client: TestClient):
    tok = client.post(
        "/api/auth/login",
        json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"},
    ).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    res = client.get("/api/analytics?days=30", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert "estimated_saved_cost" in data
    assert data["estimated_saved_cost"] >= data["total_consumed_estimated_value"]
    assert isinstance(data["waste_reduction_tip"], str)
    assert len(data["waste_reduction_tip"]) > 10
