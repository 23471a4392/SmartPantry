from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_custom_recipe_edit") as c:
        yield c


def test_edit_custom_recipe_and_protect_starters(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    recipes = client.get("/api/recipes", headers=headers).json()["recipes"]
    starter_id = next(r["id"] for r in recipes if r["is_starter"])
    assert client.patch(f"/api/recipes/{starter_id}", headers=headers, json={"title": "Hijacked"}).status_code == 403

    created = client.post(
        "/api/recipes",
        headers=headers,
        json={
            "title": "Quick Dal Bowl",
            "cuisine": "Indian",
            "meal_type": "Dinner",
            "servings": 2,
            "ingredients": [{"ingredient_name": "Lentil", "quantity": 100, "unit": "g"}],
            "instructions": [{"step_number": 1, "instruction_text": "Simmer lentils cleanly."}],
        },
    ).json()

    edited = client.patch(
        f"/api/recipes/{created['id']}",
        headers=headers,
        json={"title": "Spiced Dal Bowl", "servings": 4},
    )
    assert edited.status_code == 200
    assert edited.json()["title"] == "Spiced Dal Bowl"
    assert edited.json()["servings"] == 4
