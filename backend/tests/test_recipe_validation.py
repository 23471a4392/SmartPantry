from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_recipe_validation") as c:
        yield c


def test_recipe_create_rejects_blank_title_and_zero_servings(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    bad = client.post(
        "/api/recipes",
        headers=headers,
        json={
            "title": "   ",
            "cuisine": "Indian",
            "meal_type": "Dinner",
            "servings": 2,
            "ingredients": [{"ingredient_name": "Rice", "quantity": 100, "unit": "g"}],
            "instructions": [{"step_number": 1, "instruction_text": "Boil rice carefully."}],
        },
    )
    assert bad.status_code == 422

    bad_servings = client.post(
        "/api/recipes",
        headers=headers,
        json={
            "title": "Valid Recipe",
            "cuisine": "Indian",
            "meal_type": "Dinner",
            "servings": 0,
            "ingredients": [{"ingredient_name": "Rice", "quantity": 100, "unit": "g"}],
            "instructions": [{"step_number": 1, "instruction_text": "Boil rice carefully."}],
        },
    )
    assert bad_servings.status_code == 422
