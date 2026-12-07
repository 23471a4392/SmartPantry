from types import SimpleNamespace
from app.services.csv_service import export_ingredients_csv


def test_export_ingredients_csv_escapes_formula_prefixes():
    fake_item = SimpleNamespace(
        name="=SUM(A1:A2)",
        category="Other",
        quantity=1.0,
        unit="pcs",
        min_quantity=1.0,
        purchase_date=None,
        expiry_date=None,
        brand="+Brand",
        storage_location="Pantry shelf",
        estimated_unit_price=1.0,
        notes="@cmd",
    )
    csv_out = export_ingredients_csv([fake_item])
    assert "'=SUM(A1:A2)" in csv_out
    assert "'+Brand" in csv_out
    assert "'@cmd" in csv_out
