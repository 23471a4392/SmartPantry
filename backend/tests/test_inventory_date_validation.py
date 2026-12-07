import os
from pathlib import Path
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

TEST_DB_PATH = Path(__file__).resolve().parent / "test_inventory_date_validation.db"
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


def test_inventory_rejects_expiry_before_purchase_and_blank_name(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    bad_dates = client.post(
        "/api/inventory",
        headers=headers,
        json={
            "name": "Fresh Spinach",
            "category": "Vegetables",
            "quantity": 2,
            "unit": "bunch",
            "purchase_date": "2026-12-10",
            "expiry_date": "2026-12-05",
        },
    )
    assert bad_dates.status_code == 422

    blank_name = client.post(
        "/api/inventory",
        headers=headers,
        json={"name": "   ", "category": "Vegetables", "quantity": 1, "unit": "pcs"},
    )
    assert blank_name.status_code == 422

    ok = client.post(
        "/api/inventory",
        headers=headers,
        json={
            "name": "  Basil Leaves  ",
            "category": "Vegetables",
            "quantity": 1,
            "unit": "bunch",
            "purchase_date": "2026-12-01",
            "expiry_date": "2026-12-08",
        },
    )
    assert ok.status_code == 201
    assert ok.json()["name"] == "Basil Leaves"
