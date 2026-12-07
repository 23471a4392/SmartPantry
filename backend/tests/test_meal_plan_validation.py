import os
from pathlib import Path
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

TEST_DB_PATH = Path(__file__).resolve().parent / "test_meal_plan_validation.db"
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


def test_meal_plan_requires_recipe_or_custom_meal_and_valid_slot(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    assert client.post(
        "/api/meal-plans",
        headers=headers,
        json={"plan_date": "2026-12-07", "meal_slot": "dinner", "custom_meal_name": "   ", "servings": 2},
    ).status_code == 422

    assert client.post(
        "/api/meal-plans",
        headers=headers,
        json={"plan_date": "2026-12-07", "meal_slot": "midnight", "custom_meal_name": "Snack", "servings": 2},
    ).status_code == 422

    ok = client.post(
        "/api/meal-plans",
        headers=headers,
        json={"plan_date": "2026-12-07", "meal_slot": "dinner", "custom_meal_name": "  Khichdi Bowl  ", "servings": 2},
    )
    assert ok.status_code == 201
    assert ok.json()["custom_meal_name"] == "Khichdi Bowl"
