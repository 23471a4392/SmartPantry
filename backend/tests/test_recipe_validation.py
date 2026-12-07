import os
from pathlib import Path
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

TEST_DB_PATH = Path(__file__).resolve().parent / "test_recipe_validation.db"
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


def test_recipe_create_rejects_blank_title_and_zero_servings(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    bad = client.post(
        "/api/recipes",
        headers=headers,
        json={
            "title": "   ",
            "cuisine": "Indian",
            "meal_type": "Dinner",
            "servings": 2,
            "ingredients": [{"ingredient_name": "Rice", "quantity": 100, "unit": "g"}],
            "instructions": [{"step_number": 1, "instruction_text": "Boil rice carefully."}],
        },
    )
    assert bad.status_code == 422

    bad_servings = client.post(
        "/api/recipes",
        headers=headers,
        json={
            "title": "Valid Recipe",
            "cuisine": "Indian",
            "meal_type": "Dinner",
            "servings": 0,
            "ingredients": [{"ingredient_name": "Rice", "quantity": 100, "unit": "g"}],
            "instructions": [{"step_number": 1, "instruction_text": "Boil rice carefully."}],
        },
    )
    assert bad_servings.status_code == 422
