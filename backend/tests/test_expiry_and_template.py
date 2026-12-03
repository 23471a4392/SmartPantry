from datetime import date, timedelta
import os
from pathlib import Path
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

TEST_DB_PATH = Path(__file__).resolve().parent / "test_expiry_template.db"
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
    prev_override = app.dependency_overrides.get(get_db)
    app.dependency_overrides[get_db] = override_get_db
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    seed_demo_data_if_empty(db)
    db.close()
    with TestClient(app) as c:
        yield c
    if prev_override is not None:
        app.dependency_overrides[get_db] = prev_override
    else:
        app.dependency_overrides.pop(get_db, None)
    engine.dispose()
    app_engine.dispose()
    if TEST_DB_PATH.exists():
        try:
            TEST_DB_PATH.unlink()
        except PermissionError:
            pass


def _login(client: TestClient) -> dict[str, str]:
    r = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['token']}"}


def test_csv_template_download(client: TestClient):
    headers = _login(client)
    res = client.get("/api/inventory/template/csv", headers=headers)
    assert res.status_code == 200
    assert "text/csv" in res.headers["content-type"]
    assert "name,category,quantity,unit" in res.text
    assert "Organic Carrots" in res.text


def test_batch_discard_all_expired(client: TestClient):
    headers = _login(client)
    today = date.today()

    # Ensure at least one extra expired item exists
    client.post(
        "/api/inventory",
        headers=headers,
        json={
            "name": "Expired Cream",
            "category": "Dairy",
            "quantity": 150,
            "unit": "ml",
            "expiry_date": (today - timedelta(days=4)).isoformat(),
            "storage_location": "Refrigerator",
        },
    )

    before = client.get("/api/expiry?bucket=expired", headers=headers).json()
    assert before["counts"]["expired"] >= 1

    res = client.post("/api/expiry/discard-expired", headers=headers)
    assert res.status_code == 200
    assert res.json()["discarded_count"] == before["counts"]["expired"]

    after = client.get("/api/expiry?bucket=expired", headers=headers).json()
    assert after["counts"]["expired"] == 0
