from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_csv_duplicate_rows") as c:
        yield c


def test_csv_import_merges_duplicate_rows_in_single_file(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    csv_text = (
        "name,category,quantity,unit,expiry_date\n"
        "Organic Rolled Oats Duplicate,Grains,200,g,2026-12-28\n"
        "Rolled Oats Duplicate,Grains,300,g,2026-12-20\n"
    )
    res = client.post("/api/inventory/import/csv", headers=headers, json={"csv_text": csv_text})
    assert res.status_code == 200
    data = res.json()
    assert data["imported_count"] == 2
    assert data["merged_count"] == 1

    inv = client.get("/api/inventory?search=Rolled Oats Duplicate", headers=headers).json()["items"]
    assert len(inv) == 1
    assert inv[0]["quantity"] == 500
    assert inv[0]["expiry_date"] == "2026-12-20"
