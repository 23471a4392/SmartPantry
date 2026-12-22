from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_activity_audit") as c:
        yield c


def test_activity_stats_and_csv_export(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    stats = client.get("/api/activity/stats", headers=headers)
    assert stats.status_code == 200
    assert stats.json()["total_events"] >= 3
    assert len(stats.json()["by_actor"]) >= 1

    csv_res = client.get("/api/activity/export/csv", headers=headers)
    assert csv_res.status_code == 200
    assert "timestamp,actor,event_type,entity_type,summary" in csv_res.text
