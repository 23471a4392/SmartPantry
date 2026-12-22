from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_dashboard_categories") as c:
        yield c


def test_dashboard_includes_category_breakdown(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    res = client.get("/api/dashboard", headers={"Authorization": f"Bearer {tok}"})
    assert res.status_code == 200
    bd = res.json()["category_breakdown"]
    assert len(bd) > 0
    assert all("category" in c and c["count"] >= 1 and c["estimated_value"] >= 0 for c in bd)
