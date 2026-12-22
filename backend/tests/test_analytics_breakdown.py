from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_analytics_breakdown") as c:
        yield c


def test_analytics_category_efficiency_ratio(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    res = client.get("/api/analytics?days=30", headers=headers)
    assert res.status_code == 200
    eff = res.json()["category_efficiency"]
    assert len(eff) >= 3
    for row in eff:
        assert 0.0 <= row["efficiency_percentage"] <= 100.0
