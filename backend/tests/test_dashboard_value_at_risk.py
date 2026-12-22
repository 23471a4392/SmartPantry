from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_dashboard_value_at_risk") as c:
        yield c


def test_dashboard_computes_expiring_value_at_risk(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    res = client.get("/api/dashboard", headers={"Authorization": f"Bearer {tok}"})
    assert res.status_code == 200
    kpis = res.json()["kpis"]
    assert "expiring_value_at_risk" in kpis
    assert "expired_value_lost" in kpis
    assert kpis["expiring_value_at_risk"] >= 0
