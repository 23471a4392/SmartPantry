from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_grocery_breakdown") as c:
        yield c


def test_grocery_category_spend_breakdown(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    res = client.get("/api/grocery/estimate-breakdown", headers=headers)
    assert res.status_code == 200
    cats = res.json()["categories"]
    assert len(cats) >= 2
    assert any(c["pending_cost"] > 0 for c in cats)
