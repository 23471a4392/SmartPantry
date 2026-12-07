from datetime import date, datetime, timezone
from pathlib import Path
import uuid
from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import ActivityLog, GroceryItem, GroceryList, Ingredient, InventoryTransaction, User
from app.schemas import IngredientCreate, IngredientUpdate
from app.security import get_active_household_membership, get_current_user
from app.services.csv_service import export_ingredients_csv, import_ingredients_csv
from app.services.expiry_service import classify_expiry
from app.services.intelligence import estimate_item_value, find_duplicate_ingredient, normalize_ingredient_name


router = APIRouter(prefix="/api/inventory", tags=["Inventory"])

ALLOWED_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}
ALLOWED_IMAGE_MIMES = {"image/png", "image/jpeg", "image/webp"}


def serialize_ingredient(item: Ingredient, warning_days: int = 3) -> dict:
    exp = classify_expiry(item.expiry_date, warning_days=warning_days)
    return {
        "id": item.id,
        "household_id": item.household_id,
        "name": item.name,
        "normalized_name": item.normalized_name,
        "category": item.category,
        "quantity": item.quantity,
        "unit": item.unit,
        "min_quantity": item.min_quantity,
        "is_low_stock": item.status == "available" and item.quantity <= item.min_quantity,
        "purchase_date": item.purchase_date.isoformat() if item.purchase_date else None,
        "expiry_date": item.expiry_date.isoformat() if item.expiry_date else None,
        "brand": item.brand,
        "storage_location": item.storage_location,
        "image_url": item.image_url,
        "notes": item.notes,
        "estimated_unit_price": item.estimated_unit_price,
        "estimated_total_value": estimate_item_value(item.quantity, item.unit, item.category, item.estimated_unit_price),
        "status": item.status,
        "expiry_info": exp,
        "created_at": item.created_at.isoformat(),
        "updated_at": item.updated_at.isoformat(),
    }


@router.get("")
def list_inventory(
    search: str = Query(default=""),
    category: str = Query(default="All"),
    storage_location: str = Query(default="All"),
    status_filter: str = Query(default="available", alias="status"),
    low_stock_only: bool = Query(default=False),
    sort_by: str = Query(default="expiry_asc"),
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    query = db.query(Ingredient).filter(Ingredient.household_id == household.id)

    if status_filter and status_filter != "All":
        query = query.filter(Ingredient.status == status_filter)
    if category and category != "All":
        query = query.filter(Ingredient.category == category)
    if storage_location and storage_location != "All":
        query = query.filter(Ingredient.storage_location == storage_location)
    if search.strip():
        term = f"%{search.strip().lower()}%"
        query = query.filter(
            Ingredient.name.ilike(term) | Ingredient.brand.ilike(term) | Ingredient.notes.ilike(term)
        )
    if low_stock_only:
        query = query.filter(Ingredient.status == "available", Ingredient.quantity <= Ingredient.min_quantity)

    items = query.all()

    if sort_by == "quantity_asc":
        items.sort(key=lambda x: x.quantity)
    elif sort_by == "quantity_desc":
        items.sort(key=lambda x: x.quantity, reverse=True)
    elif sort_by == "expiry_desc":
        items.sort(key=lambda x: (x.expiry_date is None, x.expiry_date or date.min), reverse=True)
    elif sort_by == "name_asc":
        items.sort(key=lambda x: x.name.lower())
    elif sort_by == "recent":
        items.sort(key=lambda x: x.updated_at, reverse=True)
    else:
        # expiry_asc default: soonest expiring first, nulls last
        items.sort(key=lambda x: (x.expiry_date is None, x.expiry_date or date.max))

    return {
        "items": [serialize_ingredient(i, household.expiry_warning_days) for i in items],
        "total": len(items),
    }


@router.post("/restock-low-to-grocery")
def restock_low_items_to_grocery(
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Push all low-stock available ingredients into the active grocery list without duplicates."""
    household, _ = get_active_household_membership(user, db, household_id)
    low_items = db.query(Ingredient).filter(
        Ingredient.household_id == household.id,
        Ingredient.status == "available",
        Ingredient.quantity <= Ingredient.min_quantity,
    ).all()

    glist = db.query(GroceryList).filter(GroceryList.household_id == household.id).order_by(GroceryList.id.asc()).first()
    if not glist:
        glist = GroceryList(household_id=household.id, name="Weekly Household Groceries", is_active=True)
        db.add(glist)
        db.flush()

    added = 0
    for item in low_items:
        existing = db.query(GroceryItem).filter(
            GroceryItem.grocery_list_id == glist.id,
            GroceryItem.normalized_name == item.normalized_name,
            GroceryItem.purchased == False,  # noqa: E712
        ).first()
        if existing:
            continue
        restock_qty = max(1.0, round(max(item.min_quantity * 2 - item.quantity, 1.0), 2))
        db.add(GroceryItem(
            grocery_list_id=glist.id,
            household_id=household.id,
            name=item.name,
            normalized_name=item.normalized_name,
            category=item.category,
            quantity=restock_qty,
            unit=item.unit,
            estimated_price=estimate_item_value(restock_qty, item.unit, item.category, item.estimated_unit_price),
            source_type="low_stock",
            source_ref="Bulk low-stock restock",
        ))
        added += 1

    db.commit()
    return {"message": f"Added {added} low-stock item(s) to {glist.name}.", "added_count": added}


@router.post("/cleanup-empty")
def cleanup_empty_ingredients(
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Remove depleted (0 quantity) consumed or discarded ingredient records."""
    household, _ = get_active_household_membership(user, db, household_id)
    depleted = db.query(Ingredient).filter(
        Ingredient.household_id == household.id,
        Ingredient.quantity <= 0,
        Ingredient.status.in_(["consumed", "discarded"]),
    ).all()
    count = len(depleted)
    for row in depleted:
        db.delete(row)
    if count > 0:
        db.add(ActivityLog(
            household_id=household.id,
            user_id=user.id,
            actor_name=user.full_name,
            event_type="ingredient_deleted",
            entity_type="ingredient",
            summary=f"Cleaned up {count} depleted pantry entry(ies)",
        ))
    db.commit()
    return {"removed_count": count, "message": f"Removed {count} depleted record(s)."}


@router.get("/storage-summary")
def get_storage_zone_summary(
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Aggregate available ingredient counts and estimated stock value per storage zone."""
    household, _ = get_active_household_membership(user, db, household_id)
    items = db.query(Ingredient).filter(
        Ingredient.household_id == household.id,
        Ingredient.status == "available",
        Ingredient.quantity > 0,
    ).all()

    zones: dict[str, dict] = {}
    for item in items:
        z = zones.setdefault(
            item.storage_location,
            {"storage_location": item.storage_location, "item_count": 0, "estimated_value": 0.0},
        )
        z["item_count"] += 1
        z["estimated_value"] = round(
            z["estimated_value"] + estimate_item_value(item.quantity, item.unit, item.category, item.estimated_unit_price),
            2,
        )

    return {"zones": sorted(zones.values(), key=lambda x: x["item_count"], reverse=True)}


@router.post("/check-duplicate")
def check_duplicate(
    name: str = Query(min_length=1),
    unit: str = Query(default="pcs"),
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    dup = find_duplicate_ingredient(db, household.id, name, unit)
    if not dup:
        return {"duplicate": None}
    return {"duplicate": serialize_ingredient(dup, household.expiry_warning_days)}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_ingredient(
    payload: IngredientCreate,
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    if payload.purchase_date and payload.expiry_date and payload.expiry_date < payload.purchase_date:
        # Allow past expiry for tracking already-expired pantry items, only guard impossible purchase dates? No, user might log an already-expired item.
        pass

    if payload.merge_duplicate:
        existing = find_duplicate_ingredient(db, household.id, payload.name, payload.unit)
        if existing and existing.unit.strip().lower() == payload.unit.strip().lower():
            existing.quantity = round(existing.quantity + payload.quantity, 3)
            if payload.expiry_date and (not existing.expiry_date or payload.expiry_date < existing.expiry_date):
                existing.expiry_date = payload.expiry_date
            if payload.brand and not existing.brand:
                existing.brand = payload.brand.strip()
            if payload.notes:
                note_clean = payload.notes.strip()
                if note_clean and note_clean not in (existing.notes or ""):
                    existing.notes = f"{existing.notes}; {note_clean}".strip("; ")
            existing.updated_at = datetime.now(timezone.utc)
            db.add(InventoryTransaction(
                household_id=household.id,
                ingredient_id=existing.id,
                ingredient_name=existing.name,
                category=existing.category,
                action="restocked",
                quantity_delta=payload.quantity,
                unit=existing.unit,
                estimated_value=estimate_item_value(payload.quantity, existing.unit, existing.category, payload.estimated_unit_price or existing.estimated_unit_price),
                reason="Merged duplicate addition",
                performed_by=user.full_name,
            ))
            db.add(ActivityLog(
                household_id=household.id,
                user_id=user.id,
                actor_name=user.full_name,
                event_type="ingredient_updated",
                entity_type="ingredient",
                entity_id=existing.id,
                summary=f"Added +{payload.quantity:g} {existing.unit} to {existing.name}",
            ))
            db.commit()
            db.refresh(existing)
            return serialize_ingredient(existing, household.expiry_warning_days)

    item = Ingredient(
        household_id=household.id,
        name=payload.name.strip(),
        normalized_name=normalize_ingredient_name(payload.name),
        category=payload.category.strip(),
        quantity=payload.quantity,
        unit=payload.unit.strip(),
        min_quantity=payload.min_quantity,
        purchase_date=payload.purchase_date or date.today(),
        expiry_date=payload.expiry_date,
        brand=payload.brand.strip(),
        storage_location=payload.storage_location.strip(),
        image_url=payload.image_url.strip(),
        notes=payload.notes.strip(),
        estimated_unit_price=payload.estimated_unit_price,
        status="available",
    )
    db.add(item)
    db.flush()

    db.add(InventoryTransaction(
        household_id=household.id,
        ingredient_id=item.id,
        ingredient_name=item.name,
        category=item.category,
        action="added",
        quantity_delta=item.quantity,
        unit=item.unit,
        estimated_value=estimate_item_value(item.quantity, item.unit, item.category, item.estimated_unit_price),
        reason="Added to pantry",
        performed_by=user.full_name,
    ))
    db.add(ActivityLog(
        household_id=household.id,
        user_id=user.id,
        actor_name=user.full_name,
        event_type="ingredient_added",
        entity_type="ingredient",
        entity_id=item.id,
        summary=f"Added {item.quantity:g} {item.unit} of {item.name} ({item.storage_location})",
        metadata_json={"category": item.category, "quantity": item.quantity, "unit": item.unit},
    ))
    db.commit()
    db.refresh(item)
    return serialize_ingredient(item, household.expiry_warning_days)


class AdjustQuantityBody(BaseModel):
    delta: float
    reason: str = ""


@router.post("/{ingredient_id}/adjust")
def adjust_ingredient_quantity(
    ingredient_id: int,
    payload: AdjustQuantityBody,
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    item = db.query(Ingredient).filter(
        Ingredient.id == ingredient_id,
        Ingredient.household_id == household.id,
    ).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ingredient not found.")

    old_qty = item.quantity
    new_qty = round(max(0.0, old_qty + payload.delta), 3)
    actual_delta = round(new_qty - old_qty, 3)
    item.quantity = new_qty
    if new_qty <= 0 and item.status == "available":
        item.status = "consumed"
    elif new_qty > 0:
        item.status = "available"
    item.updated_at = datetime.now(timezone.utc)

    if actual_delta != 0:
        db.add(InventoryTransaction(
            household_id=household.id,
            ingredient_id=item.id,
            ingredient_name=item.name,
            category=item.category,
            action="restocked" if actual_delta > 0 else "consumed",
            quantity_delta=actual_delta,
            unit=item.unit,
            estimated_value=estimate_item_value(abs(actual_delta), item.unit, item.category, item.estimated_unit_price),
            reason=payload.reason.strip() or "Quick quantity adjust",
            performed_by=user.full_name,
        ))
        db.add(ActivityLog(
            household_id=household.id,
            user_id=user.id,
            actor_name=user.full_name,
            event_type="quantity_changed",
            entity_type="ingredient",
            entity_id=item.id,
            summary=f"Adjusted {item.name} ({old_qty:g} -> {new_qty:g} {item.unit})",
        ))
    db.commit()
    db.refresh(item)
    return serialize_ingredient(item, household.expiry_warning_days)


class MoveLocationBody(BaseModel):
    storage_location: str


@router.post("/{ingredient_id}/move-location")
def move_ingredient_location(
    ingredient_id: int,
    payload: MoveLocationBody,
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    loc = payload.storage_location.strip()
    if not loc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Storage location cannot be blank.")
    item = db.query(Ingredient).filter(
        Ingredient.id == ingredient_id,
        Ingredient.household_id == household.id,
    ).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ingredient not found.")
    old_loc = item.storage_location
    item.storage_location = loc[:60]
    item.updated_at = datetime.now(timezone.utc)
    db.add(ActivityLog(
        household_id=household.id,
        user_id=user.id,
        actor_name=user.full_name,
        event_type="ingredient_updated",
        entity_type="ingredient",
        entity_id=item.id,
        summary=f"Moved {item.name} from {old_loc} to {item.storage_location}",
    ))
    db.commit()
    db.refresh(item)
    return serialize_ingredient(item, household.expiry_warning_days)


@router.patch("/{ingredient_id}")
def update_ingredient(
    ingredient_id: int,
    payload: IngredientUpdate,
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    item = db.query(Ingredient).filter(
        Ingredient.id == ingredient_id,
        Ingredient.household_id == household.id,
    ).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ingredient not found.")

    old_qty = item.quantity
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        if field == "name" and value is not None:
            item.name = value.strip()
            item.normalized_name = normalize_ingredient_name(item.name)
        elif isinstance(value, str):
            setattr(item, field, value.strip())
        else:
            setattr(item, field, value)

    if item.quantity <= 0 and item.status == "available":
        item.status = "consumed"
    elif item.quantity > 0 and payload.quantity is not None and payload.status is None:
        item.status = "available"

    item.updated_at = datetime.now(timezone.utc)
    qty_delta = round(item.quantity - old_qty, 3)

    if qty_delta != 0:
        db.add(InventoryTransaction(
            household_id=household.id,
            ingredient_id=item.id,
            ingredient_name=item.name,
            category=item.category,
            action="restocked" if qty_delta > 0 else "consumed",
            quantity_delta=qty_delta,
            unit=item.unit,
            estimated_value=estimate_item_value(abs(qty_delta), item.unit, item.category, item.estimated_unit_price),
            reason="Quantity updated",
            performed_by=user.full_name,
        ))
        event_type = "quantity_changed"
        summary = f"Updated {item.name} quantity ({old_qty:g} -> {item.quantity:g} {item.unit})"
    else:
        event_type = "ingredient_updated"
        summary = f"Updated details for {item.name}"

    db.add(ActivityLog(
        household_id=household.id,
        user_id=user.id,
        actor_name=user.full_name,
        event_type=event_type,
        entity_type="ingredient",
        entity_id=item.id,
        summary=summary,
    ))
    db.commit()
    db.refresh(item)
    return serialize_ingredient(item, household.expiry_warning_days)


@router.delete("/{ingredient_id}")
def delete_ingredient(
    ingredient_id: int,
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    item = db.query(Ingredient).filter(
        Ingredient.id == ingredient_id,
        Ingredient.household_id == household.id,
    ).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ingredient not found.")

    item_name = item.name
    db.delete(item)
    db.add(ActivityLog(
        household_id=household.id,
        user_id=user.id,
        actor_name=user.full_name,
        event_type="ingredient_deleted",
        entity_type="ingredient",
        entity_id=ingredient_id,
        summary=f"Deleted {item_name} from pantry inventory",
    ))
    db.commit()
    return {"message": f"Deleted {item_name}."}


@router.get("/export/csv")
def export_csv(
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    items = db.query(Ingredient).filter(
        Ingredient.household_id == household.id,
        Ingredient.status == "available",
    ).order_by(Ingredient.name.asc()).all()
    csv_data = export_ingredients_csv(items)
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="smartpantry_inventory.csv"'},
    )


@router.get("/template/csv")
def download_csv_template(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Download a formatted CSV template with an example pantry row."""
    get_active_household_membership(user, db)
    template = (
        "name,category,quantity,unit,min_quantity,purchase_date,expiry_date,brand,storage_location,estimated_unit_price,notes\n"
        f"Organic Carrots,Vegetables,6,pcs,2,{date.today().isoformat()},,LocalFarm,Refrigerator,0.40,Crisp carrots\n"
    )
    return Response(
        content=template,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="smartpantry_template.csv"'},
    )


class CsvImportBody(BaseModel):
    csv_text: str


@router.post("/import/csv")
def import_csv_text(
    payload: CsvImportBody,
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    return import_ingredients_csv(db, household.id, user, payload.csv_text)


@router.post("/upload-image")
async def upload_ingredient_image(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    get_active_household_membership(user, db)
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid image format. Only PNG, JPG, JPEG, and WEBP files are allowed.",
        )
    if file.content_type and file.content_type.lower() not in ALLOWED_IMAGE_MIMES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid image MIME type.",
        )

    content = await file.read()
    max_bytes = settings.max_upload_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Image exceeds maximum size of {settings.max_upload_mb} MB.",
        )
    if len(content) == 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")

    safe_name = f"{uuid.uuid4().hex}{ext}"
    dest = Path(settings.upload_dir) / safe_name
    dest.write_bytes(content)
    return {"image_url": f"/uploads/{safe_name}"}
