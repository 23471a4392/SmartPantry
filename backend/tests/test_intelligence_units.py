import pytest

from app.services.intelligence import (
    convert_quantity,
    estimate_item_value,
    get_substitutions_for,
    normalize_ingredient_name,
)


def test_normalize_ingredient_synonyms_and_modifiers():
    assert normalize_ingredient_name("Fresh Organic Roma Tomatoes") == "tomato"
    assert normalize_ingredient_name("Basmati Rice") == "rice"
    assert normalize_ingredient_name("Plain Greek Yogurt") == "yogurt"
    assert normalize_ingredient_name("Fresh Cilantro") == "coriander"
    assert normalize_ingredient_name("Red Bell Peppers") == "capsicum"


def test_convert_quantity_across_units():
    assert convert_quantity(1.5, "kg", "g") == pytest.approx(1500.0)
    assert convert_quantity(500, "ml", "l") == pytest.approx(0.5)
    assert convert_quantity(2, "tbsp", "tsp") == pytest.approx(6.0)
    assert convert_quantity(1, "dozen", "pcs") == pytest.approx(12.0)
    # Count <-> grams heuristic for tomatoes (~120g per tomato)
    assert convert_quantity(2, "pcs", "g", "Tomatoes") == pytest.approx(240.0)


def test_substitutions_highlight_in_pantry_options():
    subs = get_substitutions_for("Butter", pantry_names={"ghee", "garlic"})
    assert len(subs) >= 2
    ghee = next(s for s in subs if s["substitute"] == "ghee")
    assert ghee["in_pantry"] is True


def test_estimate_item_value_uses_explicit_or_fallback():
    assert estimate_item_value(4, "pcs", "Vegetables", 0.5) == 2.0
    fallback = estimate_item_value(500, "g", "Dairy", 0.0)
    assert fallback == pytest.approx(3.10)
