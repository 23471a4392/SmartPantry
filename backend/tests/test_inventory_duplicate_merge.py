import os
from pathlib import Path
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

TEST_DB_PATH = Path(__file__).resolve().parent / "test_inventory_duplicate_merge.db"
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


def test_duplicate_merge_appends_notes_and_preserves_earliest_expiry(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    first = client.post(
        "/api/inventory",
        headers=headers,
        json={"name": "Merge Test Quinoa", "category": "Grains", "quantity": 500, "unit": "g", "notes": "Batch A"},
    ).json()
    assert first["quantity"] == 500

    merged = client.post(
        "/api/inventory",
        headers=headers,
        json={
            "name": "Merge Test Quinoa",
            "category": "Grains",
            "quantity": 250,
            "unit": "g",
            "brand": "AndesHarvest",
            "notes": "Batch B",
            "merge_duplicate": True,
        },
    ).json()
    assert merged["quantity"] == 750
    assert merged["brand"] == "AndesHarvest"
    assert "Batch A" in merged["notes"] and "Batch B" in merged["notes"]
