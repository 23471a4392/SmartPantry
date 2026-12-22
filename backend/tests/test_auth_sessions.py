from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_auth_sessions") as c:
        yield c


def test_list_and_revoke_all_user_sessions(client: TestClient):
    tok1 = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    tok2 = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]

    sessions_res = client.get("/api/auth/sessions", headers={"Authorization": f"Bearer {tok2}"})
    assert sessions_res.status_code == 200
    data = sessions_res.json()
    assert data["active_sessions_count"] >= 2
    assert any(s["is_current"] is True for s in data["sessions"])

    keep_res = client.post("/api/auth/logout-all?keep_current=true", headers={"Authorization": f"Bearer {tok2}"})
    assert keep_res.status_code == 200
    assert keep_res.json()["revoked_count"] >= 1

    # Earlier token should now be rejected, while current token still works
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {tok1}"}).status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {tok2}"}).status_code == 200

    # Full logout-all revokes the remaining current token as well
    all_res = client.post("/api/auth/logout-all", headers={"Authorization": f"Bearer {tok2}"})
    assert all_res.status_code == 200
    assert all_res.json()["revoked_count"] == 1
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {tok2}"}).status_code == 401
