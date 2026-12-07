from app.services.intelligence import normalize_ingredient_name


def test_culinary_regional_synonyms_normalize_consistently():
    assert normalize_ingredient_name("Fresh Organic Aubergine") == "eggplant"
    assert normalize_ingredient_name("Brinjal") == "eggplant"
    assert normalize_ingredient_name("Courgettes") == "zucchini"
    assert normalize_ingredient_name("Dhania") == "coriander"
    assert normalize_ingredient_name("Chili Flakes") == "chilli flakes"
