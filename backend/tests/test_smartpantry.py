from datetime import date, timedelta
import os
from pathlib import Path
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Isolate test database before importing app modules
TEST_DB_PATH = Path(__file__).resolve().parent / "test_smartpantry.db"
if TEST_DB_PATH.exists():
    try:
        TEST_DB_PATH.unlink()
    except PermissionError:
        pass

os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH.as_posix()}"

from app.database import Base, engine as app_engine, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import seed_demo_data_if_empty  # noqa: E402


engine = create_engine(f"sqlite:///{TEST_DB_PATH.as_posix()}", connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(scope="module")
def client():
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    seed_demo_data_if_empty(db)
    db.close()
    with TestClient(app) as c:
        yield c
    engine.dispose()
    app_engine.dispose()
    if TEST_DB_PATH.exists():
        try:
            TEST_DB_PATH.unlink()
        except PermissionError:
            pass


def _auth_headers(client: TestClient, email: str, password: str) -> dict[str, str]:
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    token = resp.json()["token"]
    return {"Authorization": f"Bearer {token}"}


def test_01_authentication_and_rbac(client: TestClient):
    owner_headers = _auth_headers(client, "maya@smartpantry.local", "SmartPantry123!")
    member_headers = _auth_headers(client, "arjun@smartpantry.local", "MemberPass123!")

    # Owner can update household settings
    ok = client.patch("/api/households/current", headers=owner_headers, json={"expiry_warning_days": 3})
    assert ok.status_code == 200

    # Member is blocked from owner-only household settings
    denied = client.patch("/api/households/current", headers=member_headers, json={"name": "Hijacked"})
    assert denied.status_code == 403

    # Unauthenticated request rejected
    unauth = client.get("/api/inventory")
    assert unauth.status_code == 401


def test_02_inventory_crud_quantity_and_persistence(client: TestClient):
    headers = _auth_headers(client, "maya@smartpantry.local", "SmartPantry123!")
    today = date.today()

    # Scenario 1: Add ingredient
    add_res = client.post(
        "/api/inventory",
        headers=headers,
        json={
            "name": "Heirloom Zucchini",
            "category": "Vegetables",
            "quantity": 4,
            "unit": "pcs",
            "min_quantity": 1,
            "expiry_date": (today + timedelta(days=2)).isoformat(),
            "storage_location": "Refrigerator",
            "brand": "LocalOrganic",
            "estimated_unit_price": 1.25,
            "notes": "Fresh zucchini",
        },
    )
    assert add_res.status_code == 201, add_res.text
    item = add_res.json()
    item_id = item["id"]
    assert item["name"] == "Heirloom Zucchini"

    # Scenario 2 & 4: Edit ingredient & update quantity
    patch_res = client.patch(
        f"/api/inventory/{item_id}",
        headers=headers,
        json={"quantity": 6, "notes": "Added two more"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["quantity"] == 6

    # Scenario 16: Verify persistence by opening a fresh DB session directly
    fresh_db = TestingSessionLocal()
    from app.models import Ingredient
    persisted = fresh_db.query(Ingredient).filter(Ingredient.id == item_id).first()
    assert persisted is not None
    assert persisted.quantity == 6
    assert persisted.notes == "Added two more"
    fresh_db.close()

    # Scenario 3: Delete ingredient
    del_res = client.delete(f"/api/inventory/{item_id}", headers=headers)
    assert del_res.status_code == 200
    list_res = client.get("/api/inventory?search=Heirloom Zucchini", headers=headers)
    assert list_res.json()["total"] == 0


def test_03_expiry_detection_and_consume_discard_analytics(client: TestClient):
    headers = _auth_headers(client, "maya@smartpantry.local", "SmartPantry123!")
    today = date.today()

    # Add an expired item and an upcoming item
    expired_item = client.post(
        "/api/inventory",
        headers=headers,
        json={
            "name": "Expired Tofu",
            "category": "Other",
            "quantity": 200,
            "unit": "g",
            "expiry_date": (today - timedelta(days=3)).isoformat(),
            "storage_location": "Refrigerator",
            "estimated_unit_price": 0.02,
        },
    ).json()

    upcoming_item = client.post(
        "/api/inventory",
        headers=headers,
        json={
            "name": "Fresh Broccoli",
            "category": "Vegetables",
            "quantity": 300,
            "unit": "g",
            "expiry_date": (today + timedelta(days=2)).isoformat(),
            "storage_location": "Refrigerator",
            "estimated_unit_price": 0.01,
        },
    ).json()

    # Scenario 5 & 6: Detect expired and upcoming expiry
    exp_res = client.get("/api/expiry", headers=headers)
    assert exp_res.status_code == 200
    exp_data = exp_res.json()
    assert "do not guarantee food safety" in exp_data["safety_disclaimer"].lower()
    ids_by_bucket = {item["id"]: item["bucket"] for item in exp_data["items"]}
    assert ids_by_bucket[expired_item["id"]] == "expired"
    assert ids_by_bucket[upcoming_item["id"]] == "within_3_days"

    before_analytics = client.get("/api/analytics?days=30", headers=headers).json()

    # Scenario 13: Mark upcoming item as consumed
    cons_res = client.post(
        f"/api/expiry/{upcoming_item['id']}/action",
        headers=headers,
        json={"action": "consumed", "reason": "Stir-fried for dinner"},
    )
    assert cons_res.status_code == 200
    assert cons_res.json()["quantity"] == 0

    # Scenario 14: Record expired item as discarded
    disc_res = client.post(
        f"/api/expiry/{expired_item['id']}/action",
        headers=headers,
        json={"action": "discarded", "reason": "Expired"},
    )
    assert disc_res.status_code == 200
    assert disc_res.json()["status"] == "discarded"

    # Scenario 15: Verify analytics updated
    after_analytics = client.get("/api/analytics?days=30", headers=headers).json()
    assert after_analytics["total_ingredients_consumed"] == before_analytics["total_ingredients_consumed"] + 1
    assert after_analytics["food_items_discarded"] == before_analytics["food_items_discarded"] + 1
    assert after_analytics["estimated_money_wasted"] > before_analytics["estimated_money_wasted"]


def test_04_recipe_matching_missing_and_grocery_flow(client: TestClient):
    headers = _auth_headers(client, "maya@smartpantry.local", "SmartPantry123!")

    # Scenario 7 & 8: Recommend recipes from inventory & identify missing ingredients
    rec_res = client.get("/api/recipes", headers=headers)
    assert rec_res.status_code == 200
    recipes = rec_res.json()["recipes"]
    assert len(recipes) >= 25
    assert any(r["is_fully_available"] for r in recipes)

    missing_recipe = next(r for r in recipes if r["missing_count"] > 0)
    assert len(missing_recipe["missing_ingredients"]) > 0

    # Scenario 9: Add missing ingredients to grocery list
    add_missing = client.post(
        f"/api/recipes/{missing_recipe['id']}/add-missing-to-grocery",
        headers=headers,
        json={},
    )
    assert add_missing.status_code == 200
    assert add_missing.json()["added_count"] + add_missing.json()["merged_count"] >= 1

    # Scenario 10: Mark grocery item as purchased
    g_res = client.get("/api/grocery/items", headers=headers).json()
    pending_item = next(i for i in g_res["items"] if not i["purchased"])
    buy_res = client.patch(
        f"/api/grocery/items/{pending_item['id']}",
        headers=headers,
        json={"purchased": True, "add_to_pantry": True},
    )
    assert buy_res.status_code == 200
    assert buy_res.json()["purchased"] is True


def test_05_meal_planner_and_grocery_requirements(client: TestClient):
    headers = _auth_headers(client, "maya@smartpantry.local", "SmartPantry123!")
    recipes = client.get("/api/recipes", headers=headers).json()["recipes"]
    missing_recipe = next(r for r in recipes if r["missing_count"] > 0)

    # Scenario 11: Create a weekly meal plan
    future_monday = (date.today() + timedelta(days=14 - date.today().weekday())).isoformat()
    plan_res = client.post(
        "/api/meal-plans",
        headers=headers,
        json={
            "plan_date": future_monday,
            "meal_slot": "dinner",
            "recipe_id": missing_recipe["id"],
            "servings": 4,
        },
    )
    assert plan_res.status_code == 201

    # Scenario 12: Generate grocery requirements from meal plan
    req_res = client.get(f"/api/meal-plans/grocery-requirements?week_start={future_monday}", headers=headers)
    assert req_res.status_code == 200
    req_data = req_res.json()
    assert len(req_data["missing_ingredients"]) >= 1

    sync_res = client.post(f"/api/meal-plans/sync-missing-to-grocery?week_start={future_monday}", headers=headers)
    assert sync_res.status_code == 200


def test_06_csv_export_import_invalid_inputs_and_empty_inventory(client: TestClient):
    headers = _auth_headers(client, "maya@smartpantry.local", "SmartPantry123!")

    # Scenario 17: CSV export & import
    csv_out = client.get("/api/inventory/export/csv", headers=headers)
    assert csv_out.status_code == 200
    assert "name,category,quantity,unit" in csv_out.text

    csv_in = (
        "name,category,quantity,unit,min_quantity,storage_location\n"
        "Imported Quinoa,Grains,500,g,100,Pantry shelf\n"
        ",Vegetables,-5,pcs,1,Refrigerator\n"
    )
    imp_res = client.post("/api/inventory/import/csv", headers=headers, json={"csv_text": csv_in})
    assert imp_res.status_code == 200
    assert imp_res.json()["imported_count"] == 1
    assert imp_res.json()["skipped_count"] == 1

    # Scenario 18: Invalid inputs rejected cleanly
    bad_qty = client.post(
        "/api/inventory",
        headers=headers,
        json={"name": "Bad", "category": "Other", "quantity": -2, "unit": "pcs"},
    )
    assert bad_qty.status_code == 422

    bad_img = client.post(
        "/api/inventory/upload-image",
        headers=headers,
        files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
    )
    assert bad_img.status_code == 400

    # Scenario 19: Empty inventory handled gracefully on dedicated new household
    reg_res = client.post(
        "/api/auth/register",
        json={
            "email": "emptykitchen@smartpantry.local",
            "full_name": "Empty Kitchen User",
            "password": "Password123!",
            "household_name": "Empty Pantry",
        },
    )
    assert reg_res.status_code == 201
    empty_headers = {"Authorization": f"Bearer {reg_res.json()['token']}"}

    dash = client.get("/api/dashboard", headers=empty_headers)
    assert dash.status_code == 200
    assert dash.json()["kpis"]["total_ingredients"] == 0
    assert dash.json()["kpis"]["recipes_available_count"] == 0

    recs = client.get("/api/recipes", headers=empty_headers)
    assert recs.status_code == 200
    assert recs.json()["summary"]["ready_count"] == 0


def test_07_cook_recipe_deduction_and_substitutions(client: TestClient):
    headers = _auth_headers(client, "maya@smartpantry.local", "SmartPantry123!")
    recipes = client.get("/api/recipes", headers=headers).json()["recipes"]
    ready_recipe = next(r for r in recipes if r["is_fully_available"])

    cook_res = client.post(
        f"/api/recipes/{ready_recipe['id']}/cook",
        headers=headers,
        json={"servings": ready_recipe["servings"], "deduct_inventory": True},
    )
    assert cook_res.status_code == 200
    assert len(cook_res.json()["deducted_items"]) >= 1

    # Verify Activity log captured recipe cooked
    act = client.get("/api/activity?event_type=recipe_cooked", headers=headers).json()
    assert len(act["logs"]) >= 1


def test_08_global_search_notifications_duplicate_merge_and_custom_settings(client: TestClient):
    headers = _auth_headers(client, "maya@smartpantry.local", "SmartPantry123!")

    # Duplicate detection & merge
    client.post(
        "/api/inventory",
        headers=headers,
        json={"name": "Sea Salt", "category": "Spices", "quantity": 100, "unit": "g"},
    )
    dup_check = client.post("/api/inventory/check-duplicate?name=Sea Salt&unit=g", headers=headers)
    assert dup_check.status_code == 200
    assert dup_check.json()["duplicate"] is not None

    merged = client.post(
        "/api/inventory",
        headers=headers,
        json={"name": "Sea Salt", "category": "Spices", "quantity": 50, "unit": "g", "merge_duplicate": True},
    )
    assert merged.status_code == 201
    assert merged.json()["quantity"] == 150

    # Global search & notifications
    search_res = client.get("/api/search?q=Tomato", headers=headers)
    assert search_res.status_code == 200
    assert len(search_res.json()["ingredients"]) >= 1
    assert len(search_res.json()["recipes"]) >= 1

    notif_res = client.get("/api/notifications", headers=headers)
    assert notif_res.status_code == 200
    assert notif_res.json()["unread_count"] >= 1

    # Custom category & unit creation
    cat_res = client.post("/api/settings/categories", headers=headers, json={"name": "Ferments"})
    assert cat_res.status_code == 201
    unit_res = client.post(
        "/api/settings/units",
        headers=headers,
        json={"name": "Jar", "abbreviation": "jar", "unit_type": "count", "to_base_factor": 1},
    )
    assert unit_res.status_code == 201


def test_09_grocery_batch_stock_and_clear_purchased(client: TestClient):
    headers = _auth_headers(client, "maya@smartpantry.local", "SmartPantry123!")
    lists_res = client.get("/api/grocery/lists", headers=headers).json()
    list_id = lists_res["lists"][0]["id"]

    # Add two items and mark them purchased without stocking yet
    i1 = client.post(
        "/api/grocery/items",
        headers=headers,
        json={"grocery_list_id": list_id, "name": "Batch Black Pepper", "category": "Spices", "quantity": 100, "unit": "g"},
    ).json()["item"]
    i2 = client.post(
        "/api/grocery/items",
        headers=headers,
        json={"grocery_list_id": list_id, "name": "Batch Coconut Milk", "category": "Beverages", "quantity": 2, "unit": "cans"},
    ).json()["item"]

    client.patch(f"/api/grocery/items/{i1['id']}", headers=headers, json={"purchased": True})
    client.patch(f"/api/grocery/items/{i2['id']}", headers=headers, json={"purchased": True})

    stock_res = client.post(f"/api/grocery/lists/{list_id}/stock-purchased", headers=headers)
    assert stock_res.status_code == 200
    assert stock_res.json()["stocked_count"] >= 2

    # Confirm stocked items now exist in pantry inventory
    inv_res = client.get("/api/inventory?search=Batch Black Pepper", headers=headers).json()
    assert inv_res["total"] == 1
    assert inv_res["items"][0]["quantity"] == 100

    # Add and mark one more purchased item, then verify clear-purchased
    i3 = client.post(
        "/api/grocery/items",
        headers=headers,
        json={"grocery_list_id": list_id, "name": "Temp Paper Towels", "category": "Other", "quantity": 1, "unit": "packs"},
    ).json()["item"]
    client.patch(f"/api/grocery/items/{i3['id']}", headers=headers, json={"purchased": True})
    clear_res = client.delete(f"/api/grocery/lists/{list_id}/clear-purchased", headers=headers)
    assert clear_res.status_code == 200
    assert clear_res.json()["cleared_count"] >= 1
