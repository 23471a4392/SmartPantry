"""Unit tests for backend configuration and CORS parsing in app.config."""

from app.config import Settings


def test_settings_defaults_and_cors_list(monkeypatch):
    monkeypatch.delenv("APP_NAME", raising=False)
    monkeypatch.delenv("CORS_ORIGINS", raising=False)

    cfg = Settings(
        _env_file=None,
        cors_origins="http://localhost:5173, http://127.0.0.1:4173 ",
        max_upload_mb=5,
    )
    assert cfg.app_name == "SmartPantry"
    assert cfg.max_upload_mb == 5
    assert cfg.cors_origin_list == ["http://localhost:5173", "http://127.0.0.1:4173"]
