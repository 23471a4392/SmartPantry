from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_avatar_validation") as c:
        yield c


def test_avatar_color_and_category_hex_validation(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    bad = client.patch("/api/auth/profile", headers=headers, json={"avatar_color": "blue"})
    assert bad.status_code == 422

    bad_short = client.patch("/api/auth/profile", headers=headers, json={"avatar_color": "#123"})
    assert bad_short.status_code == 422

    ok = client.patch("/api/auth/profile", headers=headers, json={"avatar_color": "#C66B4E"})
    assert ok.status_code == 200
    assert ok.json()["avatar_color"] == "#C66B4E"
