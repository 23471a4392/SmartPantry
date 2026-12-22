from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_backup_export") as c:
        yield c


def test_household_json_backup_rbac(client: TestClient):
    owner_tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    member_tok = client.post("/api/auth/login", json={"email": "arjun@smartpantry.local", "password": "MemberPass123!"}).json()["token"]

    denied = client.get("/api/settings/export/json", headers={"Authorization": f"Bearer {member_tok}"})
    assert denied.status_code == 403

    ok = client.get("/api/settings/export/json", headers={"Authorization": f"Bearer {owner_tok}"})
    assert ok.status_code == 200
    data = ok.json()
    assert data["household"]["name"] == "Botanical Kitchen Household"
    assert len(data["ingredients"]) >= 20
    assert len(data["custom_categories"]) >= 13
