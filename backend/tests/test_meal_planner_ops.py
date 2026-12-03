from datetime import date, timedelta
import os
from pathlib import Path
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

TEST_DB_PATH = Path(__file__).resolve().parent / "test_meal_planner_ops.db"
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


def test_copy_day_and_clear_week(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    future_mon = date.today() + timedelta(days=21 - date.today().weekday())
    future_tue = future_mon + timedelta(days=1)

    client.post(
        "/api/meal-plans",
        headers=headers,
        json={"plan_date": future_mon.isoformat(), "meal_slot": "lunch", "custom_meal_name": "Leftover Bowl", "servings": 2},
    )

    copy_res = client.post(
        f"/api/meal-plans/copy-day?source_date={future_mon.isoformat()}&target_date={future_tue.isoformat()}",
        headers=headers,
    )
    assert copy_res.status_code == 200
    assert copy_res.json()["copied_count"] == 1

    clear_res = client.delete(f"/api/meal-plans/clear-week?week_start={future_mon.isoformat()}", headers=headers)
    assert clear_res.status_code == 200
    assert clear_res.json()["cleared_count"] == 2
