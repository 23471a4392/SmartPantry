from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_auth_validation") as c:
        yield c


def test_rejects_whitespace_only_name_and_password(client: TestClient):
    res_pw = client.post(
        "/api/auth/register",
        json={"email": "blankpw@smartpantry.local", "full_name": "Valid User", "password": "      "},
    )
    assert res_pw.status_code == 422

    res_name = client.post(
        "/api/auth/register",
        json={"email": "blankname@smartpantry.local", "full_name": "   ", "password": "StrongPass123!"},
    )
    assert res_name.status_code == 422

    ok = client.post(
        "/api/auth/register",
        json={"email": "  CleanUser@SmartPantry.LOCAL  ", "full_name": "  Trimmed Chef  ", "password": "StrongPass123!"},
    )
    assert ok.status_code == 201
    assert ok.json()["user"]["full_name"] == "Trimmed Chef"
    assert ok.json()["user"]["email"] == "cleanuser@smartpantry.local"
