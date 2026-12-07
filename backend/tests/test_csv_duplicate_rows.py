import os
from pathlib import Path
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

TEST_DB_PATH = Path(__file__).resolve().parent / "test_csv_duplicate_rows.db"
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


def test_csv_import_merges_duplicate_rows_in_single_file(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    csv_text = (
        "name,category,quantity,unit,expiry_date\n"
        "Organic Rolled Oats Duplicate,Grains,200,g,2026-12-28\n"
        "Rolled Oats Duplicate,Grains,300,g,2026-12-20\n"
    )
    res = client.post("/api/inventory/import/csv", headers=headers, json={"csv_text": csv_text})
    assert res.status_code == 200
    data = res.json()
    assert data["imported_count"] == 2
    assert data["merged_count"] == 1

    inv = client.get("/api/inventory?search=Rolled Oats Duplicate", headers=headers).json()["items"]
    assert len(inv) == 1
    assert inv[0]["quantity"] == 500
    assert inv[0]["expiry_date"] == "2026-12-20"
