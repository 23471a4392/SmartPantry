from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_meal_cook_deduction") as c:
        yield c


def test_completing_meal_plan_with_deduct_inventory_updates_stock(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    client.post(
        "/api/inventory",
        headers=headers,
        json={"name": "MealCookTestRice", "category": "Grains", "quantity": 1000, "unit": "g"},
    )
    rec = client.post(
        "/api/recipes",
        headers=headers,
        json={
            "title": "Plain Steamed Test Rice",
            "cuisine": "Global",
            "meal_type": "Dinner",
            "servings": 2,
            "ingredients": [{"ingredient_name": "MealCookTestRice", "quantity": 250, "unit": "g"}],
            "instructions": [{"step_number": 1, "instruction_text": "Steam rice cleanly."}],
        },
    ).json()

    plan = client.post(
        "/api/meal-plans",
        headers=headers,
        json={"plan_date": "2026-12-09", "meal_slot": "dinner", "recipe_id": rec["id"], "servings": 2},
    ).json()

    done = client.patch(
        f"/api/meal-plans/{plan['id']}",
        headers=headers,
        json={"completed": True, "deduct_inventory": True},
    )
    assert done.status_code == 200
    assert done.json()["completed"] is True

    inv = client.get("/api/inventory?search=MealCookTestRice", headers=headers).json()["items"]
    assert inv[0]["quantity"] == 750
