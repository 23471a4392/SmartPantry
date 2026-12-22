from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_global_search") as c:
        yield c


def test_global_search_matches_recipe_ingredients_and_totals(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    res = client.get("/api/search?q=Garlic", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert data["total_hits"] >= 2
    assert len(data["ingredients"]) >= 1
    assert len(data["recipes"]) >= 2
