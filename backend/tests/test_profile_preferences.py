from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_profile_preferences") as c:
        yield c


def test_profile_avatar_color_and_preferences_persist(client: TestClient):
    tok = client.post(
        "/api/auth/login",
        json={"email": "arjun@smartpantry.local", "password": "MemberPass123!"},
    ).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    res = client.patch(
        "/api/auth/profile",
        headers=headers,
        json={
            "full_name": "Arjun K. Rao",
            "preferred_theme": "dark",
            "currency": "INR",
            "avatar_color": "#D4AC63",
        },
    )
    assert res.status_code == 200
    payload = res.json()
    assert payload["full_name"] == "Arjun K. Rao"
    assert payload["preferred_theme"] == "dark"
    assert payload["currency"] == "INR"
    assert payload["avatar_color"] == "#D4AC63"

    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["avatar_color"] == "#D4AC63"
