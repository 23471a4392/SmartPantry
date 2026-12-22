from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_recipe_dietary_matching") as c:
        yield c


def test_recipe_dietary_filter_is_case_insensitive(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    upper = client.get("/api/recipes?dietary=VEGETARIAN", headers=headers).json()["recipes"]
    lower = client.get("/api/recipes?dietary=vegetarian", headers=headers).json()["recipes"]
    assert len(upper) > 0
    assert len(upper) == len(lower)
