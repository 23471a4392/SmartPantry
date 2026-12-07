import os
from pathlib import Path
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

TEST_DB_PATH = Path(__file__).resolve().parent / "test_recipe_sorting_matrix.db"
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


def test_recipe_sort_modes_and_max_total_time_filter(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    fastest = client.get("/api/recipes?sort_by=fastest", headers=headers).json()["recipes"]
    times = [r["total_time_minutes"] for r in fastest]
    assert times == sorted(times)

    fewest = client.get("/api/recipes?sort_by=fewest_missing", headers=headers).json()["recipes"]
    missing = [r["missing_count"] for r in fewest]
    assert missing == sorted(missing)

    highest = client.get("/api/recipes?sort_by=highest_match", headers=headers).json()["recipes"]
    pcts = [r["availability_percentage"] for r in highest]
    assert pcts == sorted(pcts, reverse=True)

    quick = client.get("/api/recipes?max_total_time=20", headers=headers).json()["recipes"]
    assert len(quick) > 0
    assert all(r["total_time_minutes"] <= 20 for r in quick)
