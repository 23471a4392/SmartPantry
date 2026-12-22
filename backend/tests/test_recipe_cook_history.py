from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_recipe_cook_history") as c:
        yield c


def test_recipe_list_tracks_cook_history_count(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    first = client.get("/api/recipes", headers=headers).json()["recipes"][0]
    rid = first["id"]
    before_count = first["cook_history_count"]

    cook_res = client.post(f"/api/recipes/{rid}/cook", headers=headers, json={"servings": 2, "deduct_inventory": False})
    assert cook_res.status_code == 200

    after = next(r for r in client.get("/api/recipes", headers=headers).json()["recipes"] if r["id"] == rid)
    assert after["cook_history_count"] == before_count + 1
