from datetime import date, datetime, timezone
from sqlalchemy.orm import Session

from app.models import ActivityLog, FoodWasteRecord, Ingredient, InventoryTransaction, User
from app.services.intelligence import estimate_item_value


EXPIRY_SAFETY_DISCLAIMER = (
    "Expiry and best-before dates are advisory indicators only and do not guarantee food safety. "
    "Always inspect aroma, texture, and storage history before consuming perishable ingredients."
)


def classify_expiry(expiry_date: date | None, today: date | None = None, warning_days: int = 3) -> dict:
    ref_today = today or date.today()
    if expiry_date is None:
        return {
            "bucket": "no_expiry",
            "status_label": "No expiry set",
            "indicator_color": "green",
            "days_remaining": None,
            "priority_score": 0,
            "is_urgent": False,
            "is_expired": False,
        }

    days_remaining = (expiry_date - ref_today).days
    if days_remaining < 0:
        return {
            "bucket": "expired",
            "status_label": f"Expired {abs(days_remaining)}d ago",
            "indicator_color": "red",
            "days_remaining": days_remaining,
            "priority_score": 100 + min(abs(days_remaining), 30),
            "is_urgent": True,
            "is_expired": True,
        }
    if days_remaining == 0:
        return {
            "bucket": "today",
            "status_label": "Expires today",
            "indicator_color": "orange",
            "days_remaining": 0,
            "priority_score": 95,
            "is_urgent": True,
            "is_expired": False,
        }
    if days_remaining <= warning_days:
        return {
            "bucket": "within_3_days",
            "status_label": f"Expires in {days_remaining}d",
            "indicator_color": "orange",
            "days_remaining": days_remaining,
            "priority_score": 85 - days_remaining * 3,
            "is_urgent": True,
            "is_expired": False,
        }
    if days_remaining <= 7:
        return {
            "bucket": "within_7_days",
            "status_label": f"Expires in {days_remaining}d",
            "indicator_color": "yellow",
            "days_remaining": days_remaining,
            "priority_score": 60 - days_remaining * 2,
            "is_urgent": False,
            "is_expired": False,
        }
    if days_remaining <= 30:
        return {
            "bucket": "within_30_days",
            "status_label": f"Expires in {days_remaining}d",
            "indicator_color": "yellow",
            "days_remaining": days_remaining,
            "priority_score": 30 - int(days_remaining / 2),
            "is_urgent": False,
            "is_expired": False,
        }
    return {
        "bucket": "safe",
        "status_label": f"{days_remaining}d remaining",
        "indicator_color": "green",
        "days_remaining": days_remaining,
        "priority_score": 5,
        "is_urgent": False,
        "is_expired": False,
    }


def apply_expiry_action(
    db: Session,
    ingredient: Ingredient,
    user: User,
    action: str,
    quantity: float | None = None,
    reason: str = "",
) -> Ingredient:
    now = datetime.now(timezone.utc)
    if action == "available":
        ingredient.status = "available"
        ingredient.updated_at = now
        db.add(ActivityLog(
            household_id=ingredient.household_id,
            user_id=user.id,
            actor_name=user.full_name,
            event_type="ingredient_updated",
            entity_type="ingredient",
            entity_id=ingredient.id,
            summary=f"Kept {ingredient.name} marked as available",
            metadata_json={"action": "keep_available"},
        ))
        db.commit()
        db.refresh(ingredient)
        return ingredient

    used_qty = min(quantity, ingredient.quantity) if quantity is not None else ingredient.quantity
    if used_qty <= 0:
        used_qty = ingredient.quantity

    remaining_qty = round(max(0.0, ingredient.quantity - used_qty), 3)
    estimated_val = estimate_item_value(used_qty, ingredient.unit, ingredient.category, ingredient.estimated_unit_price)

    ingredient.quantity = remaining_qty
    if remaining_qty <= 0:
        ingredient.status = action
    ingredient.updated_at = now

    db.add(InventoryTransaction(
        household_id=ingredient.household_id,
        ingredient_id=ingredient.id,
        ingredient_name=ingredient.name,
        category=ingredient.category,
        action=action,
        quantity_delta=-used_qty,
        unit=ingredient.unit,
        estimated_value=estimated_val,
        reason=reason or f"Marked as {action}",
        performed_by=user.full_name,
    ))

    if action in ("discarded", "donated"):
        disposal_type = "donated" if action == "donated" else (
            "expired_waste" if ingredient.expiry_date and ingredient.expiry_date < date.today() else "discarded"
        )
        db.add(FoodWasteRecord(
            household_id=ingredient.household_id,
            ingredient_id=ingredient.id,
            ingredient_name=ingredient.name,
            category=ingredient.category,
            quantity=used_qty,
            unit=ingredient.unit,
            disposal_type=disposal_type,
            reason=reason or ("Expired item discarded" if disposal_type == "expired_waste" else f"Marked {action}"),
            estimated_cost=estimated_val if action == "discarded" else 0.0,
        ))

    event_map = {
        "consumed": "ingredient_consumed",
        "discarded": "ingredient_discarded",
        "donated": "ingredient_donated",
    }
    db.add(ActivityLog(
        household_id=ingredient.household_id,
        user_id=user.id,
        actor_name=user.full_name,
        event_type=event_map.get(action, "ingredient_updated"),
        entity_type="ingredient",
        entity_id=ingredient.id,
        summary=f"Marked {used_qty:g} {ingredient.unit} of {ingredient.name} as {action}",
        metadata_json={"quantity": used_qty, "unit": ingredient.unit, "remaining": remaining_qty, "reason": reason},
    ))

    db.commit()
    db.refresh(ingredient)
    return ingredient



def get_upcoming_expiry_summary(
    items: list[Ingredient],
    today: date | None = None,
    days_window: int = 7,
    warning_days: int = 3,
) -> dict:
    ref_today = today or date.today()
    expired_count = 0
    urgent_count = 0
    soon_count = 0
    for item in items:
        if getattr(item, "status", "available") != "available" or getattr(item, "quantity", 0) <= 0:
            continue
        info = classify_expiry(item.expiry_date, today=ref_today, warning_days=warning_days)
        if info["is_expired"]:
            expired_count += 1
        elif info["is_urgent"]:
            urgent_count += 1
        elif info["days_remaining"] is not None and info["days_remaining"] <= days_window:
            soon_count += 1
    return {
        "expired_count": expired_count,
        "urgent_count": urgent_count,
        "upcoming_within_window_count": soon_count,
        "window_days": days_window,
    }
