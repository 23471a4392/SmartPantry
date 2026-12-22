from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_grocery_markdown_export") as c:
        yield c


def test_grocery_markdown_checklist_export(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    res = client.get("/api/grocery/export/markdown", headers={"Authorization": f"Bearer {tok}"})
    assert res.status_code == 200
    assert "# " in res.text
    assert "- [" in res.text
