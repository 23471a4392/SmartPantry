import os
from pathlib import Path
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

TEST_DB_PATH = Path(__file__).resolve().parent / "test_grocery_stepper.db"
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


def test_grocery_inline_quantity_stepper_persistence(client: TestClient):
    tok = client.post(
        "/api/auth/login",
        json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"},
    ).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    created = client.post(
        "/api/grocery/items",
        headers=headers,
        json={
            "name": "Stepper Organic Oats",
            "category": "Grains",
            "quantity": 2.0,
            "unit": "packs",
            "estimated_price": 4.5,
        },
    )
    assert created.status_code in (200, 201)
    item_id = created.json()["item"]["id"]

    inc = client.patch(f"/api/grocery/items/{item_id}", headers=headers, json={"quantity": 3.0})
    assert inc.status_code == 200
    assert inc.json()["quantity"] == 3.0

    dec = client.patch(f"/api/grocery/items/{item_id}", headers=headers, json={"quantity": 2.0})
    assert dec.status_code == 200
    assert dec.json()["quantity"] == 2.0

    listed = client.get("/api/grocery/items", headers=headers)
    assert listed.status_code == 200
    matched = [i for i in listed.json()["items"] if i["id"] == item_id]
    assert len(matched) == 1
    assert matched[0]["quantity"] == 2.0
