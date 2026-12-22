from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_analytics_export") as c:
        yield c


def test_analytics_csv_export(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    res = client.get("/api/analytics/export/csv?days=30", headers=headers)
    assert res.status_code == 200
    assert "text/csv" in res.headers["content-type"]
    assert "section,name,count,estimated_value,notes" in res.text
    assert "Utilization (30d)" in res.text
    assert "wasted_category" in res.text
