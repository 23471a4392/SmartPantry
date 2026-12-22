from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_expiry_consume_today") as c:
        yield c


from datetime import date


def test_consume_today_batch_endpoint(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    client.post(
        "/api/inventory",
        headers=headers,
        json={"name": "SameDay Avocado", "category": "Fruits", "quantity": 2, "unit": "pcs", "expiry_date": date.today().isoformat()},
    )
    res = client.post("/api/expiry/consume-today", headers=headers)
    assert res.status_code == 200
    assert res.json()["consumed_count"] >= 1
