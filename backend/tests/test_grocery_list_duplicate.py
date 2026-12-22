from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_grocery_list_duplicate") as c:
        yield c


def test_duplicate_grocery_list_clones_pending_items(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    lists = client.get("/api/grocery/lists", headers=headers).json()["lists"]
    src_id = lists[0]["id"]
    dup = client.post(f"/api/grocery/lists/{src_id}/duplicate", headers=headers)
    assert dup.status_code == 201
    assert "(Copy)" in dup.json()["name"]
