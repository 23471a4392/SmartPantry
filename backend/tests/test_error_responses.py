from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_error_responses") as c:
        yield c


def test_missing_resources_return_structured_404_json(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    for method, path, payload in [
        ("patch", "/api/inventory/999999", {"quantity": 2}),
        ("delete", "/api/inventory/999999", None),
        ("get", "/api/recipes/999999", None),
        ("patch", "/api/grocery/items/999999", {"quantity": 1}),
        ("delete", "/api/meal-plans/999999", None),
    ]:
        fn = getattr(client, method)
        res = fn(path, headers=headers, json=payload) if payload is not None else fn(path, headers=headers)
        assert res.status_code == 404
        assert "detail" in res.json()
