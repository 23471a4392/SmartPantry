from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_custom_recipes") as c:
        yield c


def test_create_and_delete_custom_recipe_protects_starters(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    starter = next(r for r in client.get("/api/recipes", headers=headers).json()["recipes"] if r["is_starter"])
    blocked = client.delete(f"/api/recipes/{starter['id']}", headers=headers)
    assert blocked.status_code == 403

    created = client.post(
        "/api/recipes",
        headers=headers,
        json={
            "title": "Quick Garlic Toast",
            "cuisine": "Continental",
            "meal_type": "Snacks",
            "difficulty": "Easy",
            "prep_time_minutes": 3,
            "cook_time_minutes": 4,
            "servings": 1,
            "ingredients": [{"ingredient_name": "Bread", "quantity": 2, "unit": "slices"}],
            "instructions": [{"step_number": 1, "instruction_text": "Toast bread with garlic.", "duration_minutes": 4}],
        },
    )
    assert created.status_code == 201
    rid = created.json()["id"]

    deleted = client.delete(f"/api/recipes/{rid}", headers=headers)
    assert deleted.status_code == 200
