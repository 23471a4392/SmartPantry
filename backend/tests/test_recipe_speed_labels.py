from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_recipe_speed_labels") as c:
        yield c


from app.services.recipe_engine import classify_prep_speed


def test_recipe_speed_label_classification_and_api_field(client: TestClient):
    assert classify_prep_speed(15) == "Quick"
    assert classify_prep_speed(35) == "Everyday"
    assert classify_prep_speed(75) == "Slow"

    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    res = client.get("/api/recipes", headers={"Authorization": f"Bearer {tok}"})
    assert res.status_code == 200
    assert all(r["speed_label"] in ("Quick", "Everyday", "Slow") for r in res.json()["recipes"])
