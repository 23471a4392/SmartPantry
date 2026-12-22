from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_expiry_waste_csv") as c:
        yield c


def test_waste_log_csv_export_endpoint(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    res = client.get("/api/expiry/waste/export/csv", headers={"Authorization": f"Bearer {tok}"})
    assert res.status_code == 200
    assert "text/csv" in res.headers["content-type"]
    assert "ingredient_name,category,quantity" in res.text
