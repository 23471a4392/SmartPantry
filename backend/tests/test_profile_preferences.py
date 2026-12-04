import os
from pathlib import Path
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

TEST_DB_PATH = Path(__file__).resolve().parent / "test_profile_preferences.db"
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


def test_profile_avatar_color_and_preferences_persist(client: TestClient):
    tok = client.post(
        "/api/auth/login",
        json={"email": "arjun@smartpantry.local", "password": "MemberPass123!"},
    ).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    res = client.patch(
        "/api/auth/profile",
        headers=headers,
        json={
            "full_name": "Arjun K. Rao",
            "preferred_theme": "dark",
            "currency": "INR",
            "avatar_color": "#D4AC63",
        },
    )
    assert res.status_code == 200
    payload = res.json()
    assert payload["full_name"] == "Arjun K. Rao"
    assert payload["preferred_theme"] == "dark"
    assert payload["currency"] == "INR"
    assert payload["avatar_color"] == "#D4AC63"

    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["avatar_color"] == "#D4AC63"
