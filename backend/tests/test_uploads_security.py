import os
from pathlib import Path
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

TEST_DB_PATH = Path(__file__).resolve().parent / "test_uploads_security.db"
if TEST_DB_PATH.exists():
    TEST_DB_PATH.unlink()

os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH.as_posix()}"

from app.config import settings  # noqa: E402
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


def test_upload_validation_and_filename_sanitization(client: TestClient):
    # Unauthenticated request rejected
    unauth = client.post(
        "/api/inventory/upload-image",
        files={"file": ("item.png", b"\x89PNG\r\n\x1a\n", "image/png")},
    )
    assert unauth.status_code == 401

    tok = client.post(
        "/api/auth/login",
        json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"},
    ).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    # Valid PNG with traversal-like client filename gets UUID-sanitized
    valid = client.post(
        "/api/inventory/upload-image",
        headers=headers,
        files={"file": ("../../etc/passwd.png", b"\x89PNG\r\n\x1a\nvalid", "image/png")},
    )
    assert valid.status_code == 200
    image_url = valid.json()["image_url"]
    assert image_url.startswith("/uploads/")
    assert image_url.endswith(".png")
    assert "passwd" not in image_url
    assert ".." not in image_url

    uploaded_file = Path(settings.upload_dir) / Path(image_url).name
    assert uploaded_file.exists()
    uploaded_file.unlink(missing_ok=True)

    # Empty file rejected
    empty_res = client.post(
        "/api/inventory/upload-image",
        headers=headers,
        files={"file": ("empty.png", b"", "image/png")},
    )
    assert empty_res.status_code == 400
    assert "empty" in empty_res.json()["detail"].lower()

    # Invalid extension rejected
    exe_res = client.post(
        "/api/inventory/upload-image",
        headers=headers,
        files={"file": ("payload.exe", b"MZ", "application/octet-stream")},
    )
    assert exe_res.status_code == 400

    # Invalid MIME type rejected
    bad_mime = client.post(
        "/api/inventory/upload-image",
        headers=headers,
        files={"file": ("fake.png", b"not-png", "text/plain")},
    )
    assert bad_mime.status_code == 400

    # Oversized upload rejected
    too_large = b"a" * ((settings.max_upload_mb * 1024 * 1024) + 1)
    size_res = client.post(
        "/api/inventory/upload-image",
        headers=headers,
        files={"file": ("large.png", too_large, "image/png")},
    )
    assert size_res.status_code == 400
    assert "exceeds maximum size" in size_res.json()["detail"].lower()
