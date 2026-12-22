from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_csv_edge_cases") as c:
        yield c


def test_csv_import_handles_bom_and_uppercase_headers(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    bom_csv = "\ufeffName, Category ,Quantity,Unit,Expiry_Date\nBOM Millet,Grains,750,g,2026-12-30\nBad Date Item,Grains,100,g,not-a-date\n"
    res = client.post("/api/inventory/import/csv", headers=headers, json={"csv_text": bom_csv})
    assert res.status_code == 200
    data = res.json()
    assert data["imported_count"] == 1
    assert data["skipped_count"] == 1
    assert "Row 3" in data["errors"][0]
