from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_storage_summary") as c:
        yield c


def test_storage_zone_summary(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    res = client.get("/api/inventory/storage-summary", headers=headers)
    assert res.status_code == 200
    zones = res.json()["zones"]
    assert len(zones) >= 4
    assert all(z["item_count"] > 0 and z["estimated_value"] >= 0 for z in zones)
