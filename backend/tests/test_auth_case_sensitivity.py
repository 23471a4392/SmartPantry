from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_auth_case_sensitivity") as c:
        yield c


def test_case_insensitive_login_and_duplicate_register(client: TestClient):
    login_res = client.post(
        "/api/auth/login",
        json={"email": "  MAYA@SMARTPANTRY.LOCAL  ", "password": "SmartPantry123!"},
    )
    assert login_res.status_code == 200
    assert login_res.json()["user"]["email"] == "maya@smartpantry.local"

    dup_res = client.post(
        "/api/auth/register",
        json={"email": "MAYA@SmartPantry.local", "full_name": "Duplicate Maya", "password": "Password123!"},
    )
    assert dup_res.status_code == 409
