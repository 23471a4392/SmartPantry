from datetime import date, timedelta
from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_expiry_template") as c:
        yield c


def _login(client: TestClient) -> dict[str, str]:
    r = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['token']}"}


def test_csv_template_download(client: TestClient):
    headers = _login(client)
    res = client.get("/api/inventory/template/csv", headers=headers)
    assert res.status_code == 200
    assert "text/csv" in res.headers["content-type"]
    assert "name,category,quantity,unit" in res.text
    assert "Organic Carrots" in res.text


def test_batch_discard_all_expired(client: TestClient):
    headers = _login(client)
    today = date.today()

    # Ensure at least one extra expired item exists
    client.post(
        "/api/inventory",
        headers=headers,
        json={
            "name": "Expired Cream",
            "category": "Dairy",
            "quantity": 150,
            "unit": "ml",
            "expiry_date": (today - timedelta(days=4)).isoformat(),
            "storage_location": "Refrigerator",
        },
    )

    before = client.get("/api/expiry?bucket=expired", headers=headers).json()
    assert before["counts"]["expired"] >= 1

    res = client.post("/api/expiry/discard-expired", headers=headers)
    assert res.status_code == 200
    assert res.json()["discarded_count"] == before["counts"]["expired"]

    after = client.get("/api/expiry?bucket=expired", headers=headers).json()
    assert after["counts"]["expired"] == 0
