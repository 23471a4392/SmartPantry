import csv
from datetime import date
import io
from sqlalchemy.orm import Session

from app.models import ActivityLog, Ingredient, InventoryTransaction, User
from app.services.intelligence import estimate_item_value, normalize_ingredient_name


CSV_COLUMNS = [
    "name",
    "category",
    "quantity",
    "unit",
    "min_quantity",
    "purchase_date",
    "expiry_date",
    "brand",
    "storage_location",
    "estimated_unit_price",
    "notes",
]


def _safe_csv_cell(value: str) -> str:
    text = value or ""
    if text.startswith(("=", "+", "-", "@")):
        return f"'{text}"
    return text


def export_ingredients_csv(ingredients: list[Ingredient]) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=CSV_COLUMNS)
    writer.writeheader()
    for item in ingredients:
        writer.writerow({
            "name": _safe_csv_cell(item.name),
            "category": _safe_csv_cell(item.category),
            "quantity": item.quantity,
            "unit": _safe_csv_cell(item.unit),
            "min_quantity": item.min_quantity,
            "purchase_date": item.purchase_date.isoformat() if item.purchase_date else "",
            "expiry_date": item.expiry_date.isoformat() if item.expiry_date else "",
            "brand": _safe_csv_cell(item.brand),
            "storage_location": _safe_csv_cell(item.storage_location),
            "estimated_unit_price": item.estimated_unit_price,
            "notes": _safe_csv_cell(item.notes),
        })
    return buffer.getvalue()


def _parse_optional_date(val: str | None) -> date | None:
    if not val or not val.strip():
        return None
    return date.fromisoformat(val.strip())


def import_ingredients_csv(
    db: Session,
    household_id: int,
    user: User,
    csv_text: str,
) -> dict:
    cleaned_csv = csv_text.lstrip("\ufeff")
    reader = csv.DictReader(io.StringIO(cleaned_csv))
    if reader.fieldnames:
        reader.fieldnames = [h.strip().lower() for h in reader.fieldnames]
    if not reader.fieldnames or "name" not in reader.fieldnames:
        return {
            "imported_count": 0,
            "skipped_count": 0,
            "errors": ["CSV must include a header row with at least 'name', 'category', 'quantity', and 'unit' columns."],
        }

    imported = 0
    merged = 0
    pending_by_key: dict[tuple[str, str], Ingredient] = {}
    errors: list[str] = []

    for row_num, row in enumerate(reader, start=2):
        try:
            name = (row.get("name") or "").strip()
            if not name:
                raise ValueError("Missing ingredient name")
            category = (row.get("category") or "Other").strip() or "Other"
            qty_raw = (row.get("quantity") or "").strip()
            qty = float(qty_raw)
            if qty <= 0:
                raise ValueError("Quantity must be greater than 0")
            unit = (row.get("unit") or "pcs").strip() or "pcs"
            min_qty = float((row.get("min_quantity") or "1").strip() or "1")
            if min_qty < 0:
                raise ValueError("min_quantity cannot be negative")
            unit_price = float((row.get("estimated_unit_price") or "0").strip() or "0")
            if unit_price < 0:
                raise ValueError("estimated_unit_price cannot be negative")
            purchase_date = _parse_optional_date(row.get("purchase_date"))
            expiry_date = _parse_optional_date(row.get("expiry_date"))
            brand = (row.get("brand") or "").strip()[:100]
            storage_location = (row.get("storage_location") or "Pantry shelf").strip() or "Pantry shelf"
            notes = (row.get("notes") or "").strip()[:1000]

            norm = normalize_ingredient_name(name)
            row_key = (norm, unit[:30].lower())
            if row_key in pending_by_key:
                existing = pending_by_key[row_key]
                existing.quantity = round(existing.quantity + qty, 3)
                if expiry_date and (not existing.expiry_date or expiry_date < existing.expiry_date):
                    existing.expiry_date = expiry_date
                merged += 1
                ing = existing
            else:
                ing = Ingredient(
                    household_id=household_id,
                    name=name[:140],
                    normalized_name=norm,
                    category=category[:60],
                    quantity=qty,
                    unit=unit[:30],
                    min_quantity=min_qty,
                    purchase_date=purchase_date,
                    expiry_date=expiry_date,
                    brand=brand,
                    storage_location=storage_location[:60],
                    notes=notes,
                    estimated_unit_price=unit_price,
                    status="available",
                )
                db.add(ing)
                db.flush()
                pending_by_key[row_key] = ing
            db.add(InventoryTransaction(
                household_id=household_id,
                ingredient_id=ing.id,
                ingredient_name=ing.name,
                category=ing.category,
                action="added",
                quantity_delta=qty,
                unit=unit,
                estimated_value=estimate_item_value(qty, unit, category, unit_price),
                reason="CSV import",
                performed_by=user.full_name,
            ))
            imported += 1
        except Exception as exc:
            errors.append(f"Row {row_num}: {exc}")

    if imported > 0:
        db.add(ActivityLog(
            household_id=household_id,
            user_id=user.id,
            actor_name=user.full_name,
            event_type="inventory_csv_imported",
            entity_type="ingredient",
            summary=f"Imported {imported} ingredients via CSV",
            metadata_json={"imported_count": imported, "error_count": len(errors)},
        ))
        db.commit()

    return {
        "imported_count": imported,
        "merged_count": merged,
        "skipped_count": len(errors),
        "errors": errors[:25],
    }
