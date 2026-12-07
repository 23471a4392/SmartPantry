from datetime import date, datetime, timedelta, timezone
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import (
    FavouriteRecipe,
    FoodWasteRecord,
    GroceryItem,
    Ingredient,
    InventoryTransaction,
    MealPlan,
    Recipe,
    User,
)
from app.security import get_active_household_membership, get_current_user
from app.services.expiry_service import classify_expiry
from app.services.intelligence import estimate_item_value
from app.services.recipe_engine import evaluate_recipe_match


router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("")
def get_dashboard(
    days: int = Query(default=7, ge=1, le=365),
    category: str | None = Query(default=None),
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    today = date.today()
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=days)

    ing_query = db.query(Ingredient).filter(
        Ingredient.household_id == household.id,
        Ingredient.status == "available",
        Ingredient.quantity > 0,
    )
    if category and category != "All":
        ing_query = ing_query.filter(Ingredient.category == category)
    available_ingredients = ing_query.order_by(Ingredient.created_at.desc()).all()

    # All available ingredients (unfiltered) for accurate recipe matching
    all_available = (
        db.query(Ingredient)
        .filter(
            Ingredient.household_id == household.id,
            Ingredient.status == "available",
            Ingredient.quantity > 0,
        )
        .all()
    )

    expiring_soon_items = []
    expired_items = []
    low_stock_items = []
    expiring_value_at_risk = 0.0
    expired_value_lost = 0.0

    for item in available_ingredients:
        exp = classify_expiry(item.expiry_date, today=today, warning_days=household.expiry_warning_days)
        item_val = estimate_item_value(item.quantity, item.unit, item.category, item.estimated_unit_price)
        if exp["is_expired"]:
            expired_value_lost = round(expired_value_lost + item_val, 2)
            expired_items.append({"id": item.id, "name": item.name, "category": item.category, "quantity": item.quantity, "unit": item.unit, "expiry_date": item.expiry_date.isoformat() if item.expiry_date else None, **exp})
        elif exp["days_remaining"] is not None and exp["days_remaining"] <= 7:
            expiring_value_at_risk = round(expiring_value_at_risk + item_val, 2)
            expiring_soon_items.append({"id": item.id, "name": item.name, "category": item.category, "quantity": item.quantity, "unit": item.unit, "expiry_date": item.expiry_date.isoformat() if item.expiry_date else None, **exp})
        if item.quantity <= item.min_quantity:
            restock_qty = max(1.0, round(max(item.min_quantity * 2 - item.quantity, 1.0), 2))
            low_stock_items.append({
                "id": item.id,
                "name": item.name,
                "category": item.category,
                "quantity": item.quantity,
                "unit": item.unit,
                "min_quantity": item.min_quantity,
                "storage_location": item.storage_location,
                "suggested_restock_qty": restock_qty,
            })

    expiring_soon_items.sort(key=lambda x: x["priority_score"], reverse=True)
    expired_items.sort(key=lambda x: x["priority_score"], reverse=True)

    # Recipes available & today's recommended recipes
    recipes = (
        db.query(Recipe)
        .options(joinedload(Recipe.ingredients), joinedload(Recipe.instructions))
        .all()
    )
    fav_ids = {
        f.recipe_id
        for f in db.query(FavouriteRecipe).filter(
            FavouriteRecipe.household_id == household.id,
            FavouriteRecipe.user_id == user.id,
        ).all()
    }
    evaluated = [evaluate_recipe_match(r, all_available, fav_ids, today=today) for r in recipes]
    evaluated.sort(key=lambda r: (r["is_fully_available"], r["uses_expiring_ingredients"], r["recommendation_score"]), reverse=True)
    recipes_ready_count = sum(1 for r in evaluated if r["is_fully_available"])

    # Food wastage in selected period
    waste_q = db.query(FoodWasteRecord).filter(
        FoodWasteRecord.household_id == household.id,
        FoodWasteRecord.recorded_at >= cutoff,
        FoodWasteRecord.disposal_type.in_(["discarded", "expired_waste"]),
    )
    if category and category != "All":
        waste_q = waste_q.filter(FoodWasteRecord.category == category)
    waste_rows = waste_q.all()
    weekly_wastage_cost = round(sum(w.estimated_cost for w in waste_rows), 2)

    # Estimated grocery spending (pending active grocery list + recent purchases)
    grocery_q = db.query(GroceryItem).filter(GroceryItem.household_id == household.id)
    if category and category != "All":
        grocery_q = grocery_q.filter(GroceryItem.category == category)
    grocery_rows = grocery_q.all()
    pending_grocery_spend = round(sum(g.estimated_price for g in grocery_rows if not g.purchased), 2)
    recent_purchased_spend = round(
        sum(
            g.estimated_price
            for g in grocery_rows
            if g.purchased and g.purchased_at and (
                (g.purchased_at.replace(tzinfo=timezone.utc) if g.purchased_at.tzinfo is None else g.purchased_at) >= cutoff
            )
        ),
        2,
    )

    # Weekly consumption overview chart (last N days grouped daily or into 7 buckets)
    chart_days = min(days, 14) if days <= 14 else 7
    step = 1 if days <= 14 else max(1, days // 7)
    tx_q = db.query(InventoryTransaction).filter(
        InventoryTransaction.household_id == household.id,
        InventoryTransaction.created_at >= cutoff,
    )
    if category and category != "All":
        tx_q = tx_q.filter(InventoryTransaction.category == category)
    txs = tx_q.all()

    overview_series = []
    for i in range(chart_days - 1, -1, -1):
        end_d = today - timedelta(days=i * step)
        start_d = end_d - timedelta(days=step - 1)
        consumed_val = 0.0
        consumed_items = 0
        wasted_val = 0.0
        for t in txs:
            td = t.created_at.date()
            if start_d <= td <= end_d and t.action in ("consumed", "cooked_deduction"):
                consumed_val += t.estimated_value
                consumed_items += 1
        for w in waste_rows:
            wd = w.recorded_at.date()
            if start_d <= wd <= end_d:
                wasted_val += w.estimated_cost
        overview_series.append({
            "date": end_d.strftime("%b %d"),
            "consumed_items": consumed_items,
            "consumed_value": round(consumed_val, 2),
            "wasted_value": round(wasted_val, 2),
        })

    # Category breakdown across active inventory
    cat_map: dict[str, dict] = {}
    for item in available_ingredients:
        entry = cat_map.setdefault(item.category, {"category": item.category, "count": 0, "estimated_value": 0.0})
        entry["count"] += 1
        entry["estimated_value"] = round(
            entry["estimated_value"] + estimate_item_value(item.quantity, item.unit, item.category, item.estimated_unit_price),
            2,
        )
    category_breakdown = sorted(cat_map.values(), key=lambda x: x["count"], reverse=True)

    # Recently added ingredients
    recently_added = [
        {
            "id": item.id,
            "name": item.name,
            "category": item.category,
            "quantity": item.quantity,
            "unit": item.unit,
            "storage_location": item.storage_location,
            "purchase_date": item.purchase_date.isoformat() if item.purchase_date else None,
            "expiry_date": item.expiry_date.isoformat() if item.expiry_date else None,
        }
        for item in available_ingredients[:6]
    ]

    # Today's planned meals and Mon-Sun weekly progress
    today_meals = (
        db.query(MealPlan)
        .filter(MealPlan.household_id == household.id, MealPlan.plan_date == today)
        .all()
    )
    week_monday = today - timedelta(days=today.weekday())
    week_sunday = week_monday + timedelta(days=6)
    week_meals = (
        db.query(MealPlan)
        .filter(
            MealPlan.household_id == household.id,
            MealPlan.plan_date >= week_monday,
            MealPlan.plan_date <= week_sunday,
        )
        .all()
    )
    completed_meals_this_week = sum(1 for m in week_meals if m.completed)

    return {
        "household": {
            "id": household.id,
            "name": household.name,
            "currency": household.default_currency,
        },
        "filters": {"days": days, "category": category or "All"},
        "kpis": {
            "total_ingredients": len(available_ingredients),
            "expiring_soon_count": len(expiring_soon_items),
            "expired_count": len(expired_items),
            "low_stock_count": len(low_stock_items),
            "recipes_available_count": recipes_ready_count,
            "total_recipes_count": len(evaluated),
            "wastage_count": len(waste_rows),
            "wastage_estimated_cost": weekly_wastage_cost,
            "pending_grocery_spend": pending_grocery_spend,
            "recent_purchased_spend": recent_purchased_spend,
            "today_planned_meals": len(today_meals),
            "planned_meals_this_week": len(week_meals),
            "completed_meals_this_week": completed_meals_this_week,
            "expiring_value_at_risk": expiring_value_at_risk,
            "expired_value_lost": expired_value_lost,
        },
        "recently_added": recently_added,
        "upcoming_expiry_alerts": (expired_items + expiring_soon_items)[:8],
        "low_stock_alerts": low_stock_items[:6],
        "recommended_recipes": evaluated[:4],
        "consumption_overview": overview_series,
        "category_breakdown": category_breakdown,
    }
