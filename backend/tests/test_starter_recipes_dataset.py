from app.data.starter_recipes import STARTER_RECIPES


def test_starter_recipes_integrity_and_variety():
    assert len(STARTER_RECIPES) >= 32
    slugs = [r["slug"] for r in STARTER_RECIPES]
    assert len(slugs) == len(set(slugs)), "Duplicate starter recipe slugs detected"

    cuisines = {r["cuisine"] for r in STARTER_RECIPES}
    for required_cuisine in ("Indian", "South Indian", "North Indian", "Italian", "Chinese", "Mexican"):
        assert required_cuisine in cuisines

    for r in STARTER_RECIPES:
        assert len(r["ingredients"]) >= 3
        assert len(r["instructions"]) >= 2
        assert r["servings"] >= 1
