from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_notifications_severity") as c:
        yield c


def test_notifications_return_counts_by_severity_breakdown(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    res = client.get("/api/notifications", headers={"Authorization": f"Bearer {tok}"})
    assert res.status_code == 200
    data = res.json()
    sev = data["counts_by_severity"]
    assert sev["critical"] + sev["warning"] + sev["info"] == data["unread_count"]
