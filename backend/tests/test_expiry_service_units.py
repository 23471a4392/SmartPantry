from datetime import date, timedelta

from app.services.expiry_service import EXPIRY_SAFETY_DISCLAIMER, classify_expiry


def test_classify_expiry_all_buckets_and_colors():
    ref = date(2026, 12, 10)

    expired = classify_expiry(ref - timedelta(days=2), today=ref)
    assert expired["bucket"] == "expired"
    assert expired["indicator_color"] == "red"
    assert expired["is_expired"] is True

    today = classify_expiry(ref, today=ref)
    assert today["bucket"] == "today"
    assert today["indicator_color"] == "orange"
    assert today["is_urgent"] is True

    within3 = classify_expiry(ref + timedelta(days=3), today=ref, warning_days=3)
    assert within3["bucket"] == "within_3_days"
    assert within3["indicator_color"] == "orange"

    within7 = classify_expiry(ref + timedelta(days=6), today=ref, warning_days=3)
    assert within7["bucket"] == "within_7_days"
    assert within7["indicator_color"] == "yellow"

    within30 = classify_expiry(ref + timedelta(days=20), today=ref)
    assert within30["bucket"] == "within_30_days"
    assert within30["indicator_color"] == "yellow"

    safe = classify_expiry(ref + timedelta(days=45), today=ref)
    assert safe["bucket"] == "safe"
    assert safe["indicator_color"] == "green"

    none_exp = classify_expiry(None, today=ref)
    assert none_exp["bucket"] == "no_expiry"
    assert none_exp["indicator_color"] == "green"


def test_classify_expiry_custom_warning_window_and_disclaimer():
    ref = date(2026, 12, 10)
    custom = classify_expiry(ref + timedelta(days=5), today=ref, warning_days=5)
    assert custom["bucket"] == "within_3_days"
    assert custom["is_urgent"] is True
    assert "do not guarantee food safety" in EXPIRY_SAFETY_DISCLAIMER.lower()
