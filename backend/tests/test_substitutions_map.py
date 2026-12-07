from app.services.intelligence import get_substitutions_for


def test_new_pantry_substitutions_flag_in_pantry():
    subs = get_substitutions_for("Soy Sauce", pantry_names={"tamari"})
    assert len(subs) == 2
    assert any(s["substitute"] == "tamari" and s["in_pantry"] is True for s in subs)

    sugar_subs = get_substitutions_for("Sugar", pantry_names={"honey"})
    assert any(s["substitute"] == "honey" and s["in_pantry"] is True for s in sugar_subs)
