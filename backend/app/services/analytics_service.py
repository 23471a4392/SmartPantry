from collections import defaultdict
from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session

from app.models import FoodWasteRecord, GroceryItem, InventoryTransaction


FINANCIAL_ASSUMPTIONS_NOTE = (
    "Financial values are estimated from user-supplied unit prices where available. "
    "For items without a recorded price, SmartPantry applies category-average reference estimates "
    "(e.g., Vegetables ~$1.80/500g, Dairy ~$3.10/500ml, Meat ~$6.50/500g) clearly marked as estimates."
)


def compute_waste_analytics(db: Session, household_id: int, days: int = 30) -> dict:
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=days)

    transactions = (
        db.query(InventoryTransaction)
        .filter(
            InventoryTransaction.household_id == household_id,
            InventoryTransaction.created_at >= cutoff,
        )
        .all()
    )
    waste_records = (
        db.query(FoodWasteRecord)
        .filter(
            FoodWasteRecord.household_id == household_id,
            FoodWasteRecord.recorded_at >= cutoff,
        )
        .all()
    )
    purchased_groceries = (
        db.query(GroceryItem)
        .filter(
            GroceryItem.household_id == household_id,
            GroceryItem.purchased == True,  # noqa: E712
        )
        .all()
    )

    consumed_txs = [t for t in transactions if t.action in ("consumed", "cooked_deduction")]
    total_consumed_events = len(consumed_txs)
    total_consumed_value = round(sum(t.estimated_value for t in consumed_txs), 2)

    discarded_records = [w for w in waste_records if w.disposal_type in ("discarded", "expired_waste")]
    donated_records = [w for w in waste_records if w.disposal_type == "donated"]

    total_discarded_events = len(discarded_records)
    estimated_money_wasted = round(sum(w.estimated_cost for w in discarded_records), 2)
    total_donated_events = len(donated_records)
    total_donated_value = round(sum(w.estimated_cost for w in donated_records), 2)
    estimated_saved_cost = round(total_consumed_value + total_donated_value, 2)

    total_outcomes = total_consumed_events + total_donated_events + total_discarded_events
    utilization_pct = (
        round(((total_consumed_events + total_donated_events) / total_outcomes) * 100, 1)
        if total_outcomes > 0
        else 100.0
    )

    # Most wasted categories
    wasted_by_cat: dict[str, dict] = defaultdict(lambda: {"count": 0, "estimated_cost": 0.0, "quantity": 0.0})
    for w in discarded_records:
        wasted_by_cat[w.category]["count"] += 1
        wasted_by_cat[w.category]["estimated_cost"] = round(wasted_by_cat[w.category]["estimated_cost"] + w.estimated_cost, 2)
        wasted_by_cat[w.category]["quantity"] = round(wasted_by_cat[w.category]["quantity"] + w.quantity, 2)

    most_wasted_categories = sorted(
        [{"category": k, **v} for k, v in wasted_by_cat.items()],
        key=lambda x: x["estimated_cost"],
        reverse=True,
    )

    # Frequently consumed ingredients
    consumed_by_ing: dict[str, dict] = defaultdict(lambda: {"count": 0, "estimated_value": 0.0, "unit": ""})
    for t in consumed_txs:
        consumed_by_ing[t.ingredient_name]["count"] += 1
        consumed_by_ing[t.ingredient_name]["estimated_value"] = round(
            consumed_by_ing[t.ingredient_name]["estimated_value"] + t.estimated_value, 2
        )
        consumed_by_ing[t.ingredient_name]["unit"] = t.unit

    frequently_consumed = sorted(
        [{"name": k, **v} for k, v in consumed_by_ing.items()],
        key=lambda x: x["count"],
        reverse=True,
    )[:8]

    # Monthly / weekly consumption vs wastage trends (bucketed by date label)
    trend_buckets: dict[str, dict] = {}
    bucket_count = 6 if days >= 60 else (4 if days >= 28 else 7)
    step_days = max(1, days // bucket_count)
    for i in range(bucket_count - 1, -1, -1):
        bucket_end = (now - timedelta(days=i * step_days)).date()
        bucket_start = bucket_end - timedelta(days=step_days - 1)
        label = bucket_end.strftime("%b %d")
        trend_buckets[label] = {
            "label": label,
            "start": bucket_start,
            "end": bucket_end,
            "consumed_count": 0,
            "wasted_count": 0,
            "consumed_value": 0.0,
            "wasted_value": 0.0,
        }

    for t in consumed_txs:
        d = t.created_at.date()
        for b in trend_buckets.values():
            if b["start"] <= d <= b["end"]:
                b["consumed_count"] += 1
                b["consumed_value"] = round(b["consumed_value"] + t.estimated_value, 2)
                break

    for w in discarded_records:
        d = w.recorded_at.date()
        for b in trend_buckets.values():
            if b["start"] <= d <= b["end"]:
                b["wasted_count"] += 1
                b["wasted_value"] = round(b["wasted_value"] + w.estimated_cost, 2)
                break

    monthly_wastage_trends = [
        {
            "period": b["label"],
            "consumed_count": b["consumed_count"],
            "wasted_count": b["wasted_count"],
            "consumed_value": b["consumed_value"],
            "wasted_value": b["wasted_value"],
        }
        for b in trend_buckets.values()
    ]

    # Grocery purchase trends by category
    grocery_by_cat: dict[str, dict] = defaultdict(lambda: {"items_bought": 0, "estimated_spend": 0.0})
    for g in purchased_groceries:
        grocery_by_cat[g.category]["items_bought"] += max(1, g.purchase_count)
        grocery_by_cat[g.category]["estimated_spend"] = round(
            grocery_by_cat[g.category]["estimated_spend"] + (g.estimated_price * max(1, g.purchase_count)), 2
        )

    grocery_purchase_trends = sorted(
        [{"category": k, **v} for k, v in grocery_by_cat.items()],
        key=lambda x: x["estimated_spend"],
        reverse=True,
    )

    insights: list[str] = []
    if most_wasted_categories:
        top_cat = most_wasted_categories[0]
        insights.append(
            f"{top_cat['category']} accounts for the highest estimated waste (${top_cat['estimated_cost']:.2f} across {top_cat['count']} items)."
        )
    if utilization_pct >= 80:
        insights.append(f"Strong pantry efficiency: {utilization_pct}% of tracked outcomes were consumed or donated.")
    elif total_discarded_events > 0:
        insights.append(
            f"Utilization is {utilization_pct}%. Prioritizing Expiry Rescue recipes can reduce discarded food."
        )
    if frequently_consumed:
        insights.append(
            f"Top staple: {frequently_consumed[0]['name']} ({frequently_consumed[0]['count']} consumption logs)."
        )

    # Category consumption vs waste efficiency
    cat_consumed: dict[str, float] = defaultdict(float)
    for t in consumed_txs:
        cat_consumed[t.category] = round(cat_consumed[t.category] + t.estimated_value, 2)

    all_cats = sorted(set(cat_consumed.keys()) | set(wasted_by_cat.keys()))
    category_efficiency = []
    for cat in all_cats:
        c_val = cat_consumed.get(cat, 0.0)
        w_val = wasted_by_cat[cat]["estimated_cost"] if cat in wasted_by_cat else 0.0
        denom = c_val + w_val
        eff = round((c_val / denom) * 100, 1) if denom > 0 else 100.0
        category_efficiency.append({
            "category": cat,
            "consumed_value": c_val,
            "wasted_value": w_val,
            "efficiency_percentage": eff,
        })
    category_efficiency.sort(key=lambda x: x["consumed_value"] + x["wasted_value"], reverse=True)

    if most_wasted_categories:
        waste_reduction_tip = (
            f"Prioritize {most_wasted_categories[0]['category']} via Expiry Rescue recipes "
            f"to recover up to ${most_wasted_categories[0]['estimated_cost']:.2f} per {days}d window."
        )
    else:
        waste_reduction_tip = "Zero discard waste recorded in this window — keep rotating older stock forward."

    return {
        "period_days": days,
        "total_ingredients_consumed": total_consumed_events,
        "total_consumed_estimated_value": total_consumed_value,
        "estimated_saved_cost": estimated_saved_cost,
        "waste_reduction_tip": waste_reduction_tip,
        "food_items_discarded": total_discarded_events,
        "food_items_donated": total_donated_events,
        "estimated_money_wasted": estimated_money_wasted,
        "food_utilization_percentage": utilization_pct,
        "most_wasted_categories": most_wasted_categories,
        "category_efficiency": category_efficiency,
        "monthly_wastage_trends": monthly_wastage_trends,
        "frequently_consumed_ingredients": frequently_consumed,
        "grocery_purchase_trends": grocery_purchase_trends,
        "insights": insights,
        "financial_assumptions": FINANCIAL_ASSUMPTIONS_NOTE,
        "is_estimated_financial": True,
    }
