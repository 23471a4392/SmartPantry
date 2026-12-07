from datetime import date, timedelta
from types import SimpleNamespace
from app.services.expiry_service import get_upcoming_expiry_summary


def test_upcoming_expiry_window_summary_buckets():
    today = date(2026, 12, 7)
    items = [
        SimpleNamespace(status="available", quantity=1, expiry_date=today - timedelta(days=1)),
        SimpleNamespace(status="available", quantity=2, expiry_date=today + timedelta(days=2)),
        SimpleNamespace(status="available", quantity=1, expiry_date=today + timedelta(days=6)),
        SimpleNamespace(status="available", quantity=3, expiry_date=today + timedelta(days=20)),
        SimpleNamespace(status="consumed", quantity=0, expiry_date=today),
    ]
    summary = get_upcoming_expiry_summary(items, today=today, days_window=7, warning_days=3)
    assert summary == {
        "expired_count": 1,
        "urgent_count": 1,
        "upcoming_within_window_count": 1,
        "window_days": 7,
    }
