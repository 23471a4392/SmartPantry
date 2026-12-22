from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_expiry_location_counts") as c:
        yield c


def test_expiry_tracker_includes_by_location_summary(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    res = client.get("/api/expiry", headers={"Authorization": f"Bearer {tok}"})
    assert res.status_code == 200
    locs = res.json()["by_location"]
    assert len(locs) > 0
    assert all("storage_location" in l and l["total"] >= 1 for l in locs)
