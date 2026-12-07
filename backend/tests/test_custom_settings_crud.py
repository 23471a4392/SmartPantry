import os
from pathlib import Path
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

TEST_DB_PATH = Path(__file__).resolve().parent / "test_custom_settings_crud.db"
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


def test_custom_categories_and_units_crud_and_member_rbac(client: TestClient):
    owner_tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    member_tok = client.post("/api/auth/login", json={"email": "arjun@smartpantry.local", "password": "MemberPass123!"}).json()["token"]
    owner_h = {"Authorization": f"Bearer {owner_tok}"}
    member_h = {"Authorization": f"Bearer {member_tok}"}

    # Member blocked from creating custom category
    assert client.post("/api/settings/categories", headers=member_h, json={"name": "Condiments", "color": "#183D32"}).status_code == 403

    cat = client.post("/api/settings/categories", headers=owner_h, json={"name": "Ferments", "color": "#C66B4E"})
    assert cat.status_code == 201
    cat_id = cat.json()["id"]

    # Default category cannot be deleted (400)
    cats = client.get("/api/settings/categories", headers=owner_h).json()["categories"]
    default_id = next(c["id"] for c in cats if c["is_default"])
    assert client.delete(f"/api/settings/categories/{default_id}", headers=owner_h).status_code == 400

    assert client.delete(f"/api/settings/categories/{cat_id}", headers=owner_h).status_code == 200

    unit = client.post(
        "/api/settings/units",
        headers=owner_h,
        json={"name": "Scoop", "abbreviation": "scp", "unit_type": "count", "to_base_factor": 1.0},
    )
    assert unit.status_code == 201
