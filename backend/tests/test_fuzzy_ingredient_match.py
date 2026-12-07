from app.services.intelligence import matches_ingredient_query


def test_fuzzy_ingredient_query_matches_synonyms_and_modifiers():
    assert matches_ingredient_query("Fresh Organic Greek Yogurt", "curd") is True
    assert matches_ingredient_query("Garbanzo Beans", "chickpea") is True
    assert matches_ingredient_query("Roma Tomatoes", "cheese") is False
