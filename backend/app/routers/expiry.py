from collections import defaultdict
from datetime import date
import csv
import io
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import FoodWasteRecord, Ingredient, Recipe, User
from app.schemas import ExpiryActionRequest
from app.security import get_active_household_membership, get_current_user
from app.services.expiry_service import EXPIRY_SAFETY_DISCLAIMER, apply_expiry_action, classify_expiry
from app.services.recipe_engine import evaluate_recipe_match


router = APIRouter(prefix="/api/expiry", tags=["Expiry Tracker"])


@router.get("")
def get_expiry_tracker(
    bucket: str = Query(default="all"),
    category: str = Query(default="All"),
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    today = date.today()

    query = db.query(Ingredient).filter(
        Ingredient.household_id == household.id,
        Ingredient.status == "available",
        Ingredient.quantity > 0,
    )
    if category and category != "All":
        query = query.filter(Ingredient.category == category)

    items = query.all()
    counts = {
        "expired": 0,
        "today": 0,
        "within_3_days": 0,
        "within_7_days": 0,
        "within_30_days": 0,
        "safe": 0,
        "no_expiry": 0,
    }

    enriched = []
    calendar_map: dict[str, list[dict]] = defaultdict(list)
    loc_summary: dict[str, dict] = {}

    for item in items:
        exp = classify_expiry(item.expiry_date, today=today, warning_days=household.expiry_warning_days)
        counts[exp["bucket"]] += 1
        loc_row = loc_summary.setdefault(
            item.storage_location,
            {"storage_location": item.storage_location, "total": 0, "urgent_or_expired": 0},
        )
        loc_row["total"] += 1
        if exp["is_expired"] or exp["is_urgent"]:
            loc_row["urgent_or_expired"] += 1

        row = {
            "id": item.id,
            "name": item.name,
            "category": item.category,
            "quantity": item.quantity,
            "unit": item.unit,
            "storage_location": item.storage_location,
            "brand": item.brand,
            "purchase_date": item.purchase_date.isoformat() if item.purchase_date else None,
            "expiry_date": item.expiry_date.isoformat() if item.expiry_date else None,
            "notes": item.notes,
            "status": item.status,
            **exp,
        }
        if item.expiry_date:
            calendar_map[item.expiry_date.isoformat()].append({
                "id": item.id,
                "name": item.name,
                "indicator_color": exp["indicator_color"],
                "bucket": exp["bucket"],
                "quantity": item.quantity,
                "unit": item.unit,
            })

        if bucket == "all" or exp["bucket"] == bucket:
            enriched.append(row)

    enriched.sort(key=lambda x: (-x["priority_score"], x["expiry_date"] or "9999-12-31"))

    return {
        "safety_disclaimer": EXPIRY_SAFETY_DISCLAIMER,
        "counts": counts,
        "items": enriched,
        "calendar": dict(calendar_map),
        "by_location": sorted(loc_summary.values(), key=lambda x: x["total"], reverse=True),
    }


@router.get("/rescue-recipes")
def get_expiry_rescue_recipes(
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return top recipes ranked by expiring-ingredient rescue coverage."""
    household, _ = get_active_household_membership(user, db, household_id)
    pantry = db.query(Ingredient).filter(
        Ingredient.household_id == household.id,
        Ingredient.status == "available",
        Ingredient.quantity > 0,
    ).all()
    recipes = db.query(Recipe).options(joinedload(Recipe.ingredients), joinedload(Recipe.instructions)).all()
    evaluated = [evaluate_recipe_match(r, pantry) for r in recipes]
    rescue = [r for r in evaluated if r["uses_expiring_ingredients"]]
    rescue.sort(
        key=lambda r: (len(r["expiring_ingredients_used"]), r["availability_percentage"]),
        reverse=True,
    )
    return {"rescue_recipes": rescue[:6]}


@router.post("/discard-expired")
def discard_all_expired(
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Batch-discard all expired available ingredients and log FoodWasteRecord entries."""
    household, _ = get_active_household_membership(user, db, household_id)
    today = date.today()
    items = db.query(Ingredient).filter(
        Ingredient.household_id == household.id,
        Ingredient.status == "available",
        Ingredient.quantity > 0,
        Ingredient.expiry_date.is_not(None),
        Ingredient.expiry_date < today,
    ).all()

    discarded_count = 0
    for item in items:
        apply_expiry_action(
            db=db,
            ingredient=item,
            user=user,
            action="discarded",
            reason="Batch discard of expired inventory",
        )
        discarded_count += 1

    return {
        "message": f"Discarded {discarded_count} expired ingredient(s).",
        "discarded_count": discarded_count,
    }


@router.post("/consume-today")
def consume_expiring_today(
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Mark all available ingredients expiring today as consumed."""
    household, _ = get_active_household_membership(user, db, household_id)
    today = date.today()
    items = db.query(Ingredient).filter(
        Ingredient.household_id == household.id,
        Ingredient.status == "available",
        Ingredient.quantity > 0,
        Ingredient.expiry_date == today,
    ).all()
    consumed_count = 0
    for item in items:
        apply_expiry_action(
            db=db,
            ingredient=item,
            user=user,
            action="consumed",
            reason="Batch consumed on expiry date",
        )
        consumed_count += 1
    return {
        "consumed_count": consumed_count,
        "message": f"Consumed {consumed_count} item(s) expiring today.",
    }


@router.get("/waste/export/csv")
def export_waste_records_csv(
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Export discarded and donated food waste log records as CSV."""
    household, _ = get_active_household_membership(user, db, household_id)
    rows = (
        db.query(FoodWasteRecord)
        .filter(FoodWasteRecord.household_id == household.id)
        .order_by(FoodWasteRecord.recorded_at.desc())
        .all()
    )
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["recorded_at", "ingredient_name", "category", "quantity", "unit", "disposal_type", "estimated_cost", "reason"])
    for r in rows:
        writer.writerow([
            r.recorded_at.isoformat(),
            r.ingredient_name,
            r.category,
            r.quantity,
            r.unit,
            r.disposal_type,
            r.estimated_cost,
            r.reason,
        ])
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="smartpantry_waste_log.csv"'},
    )


@router.post("/{ingredient_id}/action")
def perform_expiry_action(
    ingredient_id: int,
    payload: ExpiryActionRequest,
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

    updated = apply_expiry_action(
        db=db,
        ingredient=item,
        user=user,
        action=payload.action,
        quantity=payload.quantity,
        reason=payload.reason,
    )
    return {
        "message": f"Updated {updated.name} ({payload.action}).",
        "ingredient_id": updated.id,
        "quantity": updated.quantity,
        "status": updated.status,
    }
