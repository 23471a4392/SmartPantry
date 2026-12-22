from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_recipe_duplicate_title") as c:
        yield c


def test_create_custom_recipe_rejects_duplicate_title_case_insensitive(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}
    body = {
        "title": "Household Green Smoothie",
        "cuisine": "Global",
        "meal_type": "Breakfast",
        "servings": 2,
        "ingredients": [{"ingredient_name": "Spinach", "quantity": 50, "unit": "g"}],
        "instructions": [{"step_number": 1, "instruction_text": "Blend spinach until smooth."}],
    }
    assert client.post("/api/recipes", headers=headers, json=body).status_code == 201
    dup = {**body, "title": "household green smoothie"}
    assert client.post("/api/recipes", headers=headers, json=dup).status_code == 409
