from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_household_last_owner_guard") as c:
        yield c


def test_household_protects_last_owner_and_allows_promotion(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    members = client.get("/api/households/current", headers=headers).json()["members"]
    owner = next(m for m in members if m["role"] == "owner")
    member = next(m for m in members if m["role"] == "member")

    assert client.patch(f"/api/households/members/{owner['id']}", headers=headers, json={"role": "member"}).status_code == 400

    prom = client.patch(f"/api/households/members/{member['id']}", headers=headers, json={"role": "owner"})
    assert prom.status_code == 200
    demote_back = client.patch(f"/api/households/members/{member['id']}", headers=headers, json={"role": "member"})
    assert demote_back.status_code == 200
