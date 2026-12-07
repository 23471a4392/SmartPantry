from types import SimpleNamespace
from app.services.intelligence import calculate_total_pantry_value


def test_calculate_total_pantry_value_filters_available_positive_items():
    items = [
        SimpleNamespace(status="available", quantity=2.0, unit="pcs", category="Vegetables", estimated_unit_price=1.5),
        SimpleNamespace(status="consumed", quantity=3.0, unit="pcs", category="Fruits", estimated_unit_price=2.0),
        SimpleNamespace(status="available", quantity=0.0, unit="kg", category="Grains", estimated_unit_price=4.0),
        SimpleNamespace(status="available", quantity=1.0, unit="l", category="Dairy", estimated_unit_price=3.25),
    ]
    assert calculate_total_pantry_value(items) == 6.25
