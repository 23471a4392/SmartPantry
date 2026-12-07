import pytest
from app.services.intelligence import convert_quantity


def test_imperial_volume_and_small_unit_conversions():
    pints_to_ml = convert_quantity(1.0, "pint", "ml")
    assert pints_to_ml is not None
    assert pints_to_ml == pytest.approx(473.176, rel=1e-3)

    quart_to_pints = convert_quantity(1.0, "quart", "pint")
    assert quart_to_pints == pytest.approx(2.0, rel=1e-2)

    fl_oz_to_ml = convert_quantity(2.0, "fl oz", "ml")
    assert fl_oz_to_ml == pytest.approx(59.147, rel=1e-3)
