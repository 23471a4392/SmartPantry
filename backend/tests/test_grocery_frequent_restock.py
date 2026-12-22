from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_grocery_frequent_restock") as c:
        yield c


def test_add_frequent_grocery_items_endpoint(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    res = client.post("/api/grocery/items/add-frequent?limit=3", headers=headers)
    assert res.status_code == 200
    assert res.json()["added_count"] >= 0
