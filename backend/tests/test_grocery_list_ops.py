from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_grocery_list_ops") as c:
        yield c


def test_rename_and_delete_grocery_list(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    lists = client.get("/api/grocery/lists", headers=headers).json()["lists"]
    sole_id = lists[0]["id"]
    cannot_del = client.delete(f"/api/grocery/lists/{sole_id}", headers=headers)
    assert cannot_del.status_code == 400

    created = client.post("/api/grocery/lists", headers=headers, json={"name": "Party Supplies"}).json()
    renamed = client.patch(f"/api/grocery/lists/{created['id']}", headers=headers, json={"name": "Weekend Dinner Party"})
    assert renamed.status_code == 200
    assert renamed.json()["name"] == "Weekend Dinner Party"

    deleted = client.delete(f"/api/grocery/lists/{created['id']}", headers=headers)
    assert deleted.status_code == 200
