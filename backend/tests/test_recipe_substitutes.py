from types import SimpleNamespace

from app.services.recipe_engine import evaluate_recipe_match


def test_pantry_substitutes_count_detects_in_pantry_swaps():
    fake_recipe = SimpleNamespace(
        id=999,
        title="Mock Butter Toast",
        slug="mock-butter-toast",
        description="Test recipe",
        cuisine="Continental",
        meal_type="Breakfast",
        difficulty="Easy",
        prep_time_minutes=5,
        cook_time_minutes=5,
        servings=1,
        dietary_tags=["Vegetarian"],
        image_url="",
        is_starter=False,
        ingredients=[
            SimpleNamespace(id=1, ingredient_name="Butter", normalized_name="butter", quantity=20, unit="g", is_optional=False, substitutes=[]),
            SimpleNamespace(id=2, ingredient_name="Bread", normalized_name="bread", quantity=2, unit="slices", is_optional=False, substitutes=[]),
        ],
        instructions=[],
    )
    pantry = [
        SimpleNamespace(id=10, name="Olive Oil", normalized_name="cooking oil", quantity=200, unit="ml", status="available", expiry_date=None),
        SimpleNamespace(id=11, name="Ghee", normalized_name="ghee", quantity=100, unit="g", status="available", expiry_date=None),
        SimpleNamespace(id=12, name="Bread", normalized_name="bread", quantity=4, unit="slices", status="available", expiry_date=None),
    ]
    result = evaluate_recipe_match(fake_recipe, pantry)
    assert result["missing_count"] == 1
    assert result["pantry_substitutes_count"] == 1
