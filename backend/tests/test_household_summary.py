from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_household_summary") as c:
        yield c


def test_household_summary_and_member_contributions(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "arjun@smartpantry.local", "password": "MemberPass123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    res = client.get("/api/households/summary", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert data["available_ingredients"] >= 20
    assert len(data["member_contributions"]) >= 2
    assert any(m["display_name"] == "Maya Nair" for m in data["member_contributions"])
