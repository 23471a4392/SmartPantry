from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_custom_settings_crud") as c:
        yield c


def test_custom_categories_and_units_crud_and_member_rbac(client: TestClient):
    owner_tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    member_tok = client.post("/api/auth/login", json={"email": "arjun@smartpantry.local", "password": "MemberPass123!"}).json()["token"]
    owner_h = {"Authorization": f"Bearer {owner_tok}"}
    member_h = {"Authorization": f"Bearer {member_tok}"}

    # Member blocked from creating custom category
    assert client.post("/api/settings/categories", headers=member_h, json={"name": "Condiments", "color": "#183D32"}).status_code == 403

    cat = client.post("/api/settings/categories", headers=owner_h, json={"name": "Ferments", "color": "#C66B4E"})
    assert cat.status_code == 201
    cat_id = cat.json()["id"]

    # Default category cannot be deleted (400)
    cats = client.get("/api/settings/categories", headers=owner_h).json()["categories"]
    default_id = next(c["id"] for c in cats if c["is_default"])
    assert client.delete(f"/api/settings/categories/{default_id}", headers=owner_h).status_code == 400

    assert client.delete(f"/api/settings/categories/{cat_id}", headers=owner_h).status_code == 200

    unit = client.post(
        "/api/settings/units",
        headers=owner_h,
        json={"name": "Scoop", "abbreviation": "scp", "unit_type": "count", "to_base_factor": 1.0},
    )
    assert unit.status_code == 201
