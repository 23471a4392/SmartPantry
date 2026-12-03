import csv
import io
from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.security import get_active_household_membership, get_current_user
from app.services.analytics_service import compute_waste_analytics


router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get("")
def get_analytics(
    days: int = Query(default=30, ge=1, le=365),
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    return compute_waste_analytics(db, household.id, days=days)


@router.get("/export/csv")
def export_analytics_csv(
    days: int = Query(default=30, ge=1, le=365),
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Export food waste, utilization, and category cost summary as CSV."""
    household, _ = get_active_household_membership(user, db, household_id)
    report = compute_waste_analytics(db, household.id, days=days)

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["section", "name", "count", "estimated_value", "notes"])
    writer.writerow([
        "summary",
        f"Utilization ({days}d)",
        report["total_ingredients_consumed"],
        report["total_consumed_estimated_value"],
        f"{report['food_utilization_percentage']}% utilization",
    ])
    writer.writerow([
        "summary",
        f"Discarded Waste ({days}d)",
        report["food_items_discarded"],
        report["estimated_money_wasted"],
        "Estimated cost (assumptions apply)",
    ])
    for cat in report["most_wasted_categories"]:
        writer.writerow(["wasted_category", cat["category"], cat["count"], cat["estimated_cost"], f"qty={cat['quantity']}"])
    for ing in report["frequently_consumed_ingredients"]:
        writer.writerow(["frequently_consumed", ing["name"], ing["count"], ing["estimated_value"], ing["unit"]])

    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="smartpantry_analytics_{days}d.csv"'},
    )
