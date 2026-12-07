import os
from pathlib import Path
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

TEST_DB_PATH = Path(__file__).resolve().parent / "test_household_isolation.db"
if TEST_DB_PATH.exists():
    TEST_DB_PATH.unlink()

os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH.as_posix()}"

from app.database import Base, engine as app_engine, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import seed_demo_data_if_empty  # noqa: E402

engine = create_engine(f"sqlite:///{TEST_DB_PATH.as_posix()}", connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(scope="module")
def client():
    prev = app.dependency_overrides.get(get_db)
    app.dependency_overrides[get_db] = override_get_db
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    seed_demo_data_if_empty(db)
    db.close()
    with TestClient(app) as c:
        yield c
    if prev is not None:
        app.dependency_overrides[get_db] = prev
    else:
        app.dependency_overrides.pop(get_db, None)
    engine.dispose()
    app_engine.dispose()
    if TEST_DB_PATH.exists():
        try:
            TEST_DB_PATH.unlink()
        except PermissionError:
            pass


def test_household_data_is_strictly_isolated_between_users(client: TestClient):
    tok_a = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers_a = {"Authorization": f"Bearer {tok_a}"}

    item_a = client.post(
        "/api/inventory",
        headers=headers_a,
        json={"name": "HouseholdA Exclusive Saffron", "category": "Spices", "quantity": 1, "unit": "packs"},
    ).json()

    reg_b = client.post(
        "/api/auth/register",
        json={
            "email": "userb@smartpantry.local",
            "full_name": "Chef B",
            "password": "Password123!",
            "household_name": "Household B",
        },
    ).json()
    headers_b = {"Authorization": f"Bearer {reg_b['token']}"}

    inv_b = client.get("/api/inventory?search=HouseholdA Exclusive Saffron", headers=headers_b).json()
    assert inv_b["total"] == 0

    # Cross-household mutation is rejected with 404 (filtered by active household)
    assert client.delete(f"/api/inventory/{item_a['id']}", headers=headers_b).status_code == 404
    # Cross-household access via explicit household_id query param is rejected with 403
    assert client.get(f"/api/inventory?household_id={item_a['household_id']}", headers=headers_b).status_code == 403
