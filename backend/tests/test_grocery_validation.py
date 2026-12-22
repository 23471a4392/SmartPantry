from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_grocery_validation") as c:
        yield c


def test_grocery_item_bounds_and_blank_name_rejected(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    assert client.post("/api/grocery/items", headers=headers, json={"name": "   ", "quantity": 1, "unit": "pcs"}).status_code == 422
    assert client.post("/api/grocery/items", headers=headers, json={"name": "Apples", "quantity": 0, "unit": "pcs"}).status_code == 422
    assert client.post("/api/grocery/items", headers=headers, json={"name": "Apples", "quantity": 2, "unit": "pcs", "estimated_price": -1}).status_code == 422
    assert client.post("/api/grocery/items", headers=headers, json={"name": "Apples", "quantity": 2, "unit": "pcs", "estimated_price": 250000}).status_code == 422
