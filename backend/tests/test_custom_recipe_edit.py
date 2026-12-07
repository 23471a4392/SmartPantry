import os
from pathlib import Path
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

TEST_DB_PATH = Path(__file__).resolve().parent / "test_custom_recipe_edit.db"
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


def test_edit_custom_recipe_and_protect_starters(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    recipes = client.get("/api/recipes", headers=headers).json()["recipes"]
    starter_id = next(r["id"] for r in recipes if r["is_starter"])
    assert client.patch(f"/api/recipes/{starter_id}", headers=headers, json={"title": "Hijacked"}).status_code == 403

    created = client.post(
        "/api/recipes",
        headers=headers,
        json={
            "title": "Quick Dal Bowl",
            "cuisine": "Indian",
            "meal_type": "Dinner",
            "servings": 2,
            "ingredients": [{"ingredient_name": "Lentil", "quantity": 100, "unit": "g"}],
            "instructions": [{"step_number": 1, "instruction_text": "Simmer lentils cleanly."}],
        },
    ).json()

    edited = client.patch(
        f"/api/recipes/{created['id']}",
        headers=headers,
        json={"title": "Spiced Dal Bowl", "servings": 4},
    )
    assert edited.status_code == 200
    assert edited.json()["title"] == "Spiced Dal Bowl"
    assert edited.json()["servings"] == 4
