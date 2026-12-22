from app.config import settings
from pathlib import Path
from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_uploads_security") as c:
        yield c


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
