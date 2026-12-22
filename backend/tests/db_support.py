"""Shared isolated SQLite TestClient fixture helper for SmartPantry backend tests."""

from contextlib import contextmanager
import os
from pathlib import Path
from typing import Iterator
import uuid

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


def _safe_unlink(path: Path) -> None:
    if path.exists():
        try:
            path.unlink()
        except PermissionError:
            pass


@contextmanager
def isolated_test_client(db_stem: str) -> Iterator[TestClient]:
    """Provision an isolated seeded SQLite DB + TestClient and dispose cleanly."""
    db_path = Path(__file__).resolve().parent / f"{db_stem}_{uuid.uuid4().hex[:8]}.db"
    _safe_unlink(db_path)
    os.environ.setdefault("DATABASE_URL", f"sqlite:///{db_path.as_posix()}")

    from app.database import Base, engine as app_engine, get_db
    from app.main import app
    from app.seed import seed_demo_data_if_empty

    engine = create_engine(f"sqlite:///{db_path.as_posix()}", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    prev = app.dependency_overrides.get(get_db)
    app.dependency_overrides[get_db] = override_get_db
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        seed_demo_data_if_empty(db)
    finally:
        db.close()

    try:
        with TestClient(app) as client:
            yield client
    finally:
        if prev is not None:
            app.dependency_overrides[get_db] = prev
        else:
            app.dependency_overrides.pop(get_db, None)
        engine.dispose()
        app_engine.dispose()
        _safe_unlink(db_path)
