from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_expiry_rescue") as c:
        yield c


def test_expiry_rescue_recipes_ranking(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    res = client.get("/api/expiry/rescue-recipes", headers=headers)
    assert res.status_code == 200
    recipes = res.json()["rescue_recipes"]
    assert len(recipes) >= 1
    assert all(r["uses_expiring_ingredients"] for r in recipes)
