from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_grocery_stepper") as c:
        yield c


def test_grocery_inline_quantity_stepper_persistence(client: TestClient):
    tok = client.post(
        "/api/auth/login",
        json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"},
    ).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    created = client.post(
        "/api/grocery/items",
        headers=headers,
        json={
            "name": "Stepper Organic Oats",
            "category": "Grains",
            "quantity": 2.0,
            "unit": "packs",
            "estimated_price": 4.5,
        },
    )
    assert created.status_code in (200, 201)
    item_id = created.json()["item"]["id"]

    inc = client.patch(f"/api/grocery/items/{item_id}", headers=headers, json={"quantity": 3.0})
    assert inc.status_code == 200
    assert inc.json()["quantity"] == 3.0

    dec = client.patch(f"/api/grocery/items/{item_id}", headers=headers, json={"quantity": 2.0})
    assert dec.status_code == 200
    assert dec.json()["quantity"] == 2.0

    listed = client.get("/api/grocery/items", headers=headers)
    assert listed.status_code == 200
    matched = [i for i in listed.json()["items"] if i["id"] == item_id]
    assert len(matched) == 1
    assert matched[0]["quantity"] == 2.0
