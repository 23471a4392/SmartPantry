from datetime import date, datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import ActivityLog, GroceryItem, GroceryList, Ingredient, MealPlan, Recipe, User
from app.schemas import DuplicateWeekRequest, MealPlanCreate, MealPlanUpdate
from app.security import get_active_household_membership, get_current_user
from app.services.intelligence import convert_quantity, estimate_item_value, normalize_ingredient_name
from app.services.recipe_engine import cook_recipe_and_deduct, evaluate_recipe_match


router = APIRouter(prefix="/api/meal-plans", tags=["Meal Planner"])


def _get_week_bounds(week_start: date | None) -> tuple[date, date]:
    base = week_start or date.today()
    monday = base - timedelta(days=base.weekday())
    sunday = monday + timedelta(days=6)
    return monday, sunday


def _serialize_plan(plan: MealPlan) -> dict:
    return {
        "id": plan.id,
        "plan_date": plan.plan_date.isoformat(),
        "day_of_week": plan.day_of_week,
        "meal_slot": plan.meal_slot,
        "recipe_id": plan.recipe_id,
        "recipe_title": plan.recipe.title if plan.recipe else plan.custom_meal_name,
        "recipe_cuisine": plan.recipe.cuisine if plan.recipe else "Custom",
        "total_time_minutes": (plan.recipe.prep_time_minutes + plan.recipe.cook_time_minutes) if plan.recipe else 0,
        "custom_meal_name": plan.custom_meal_name,
        "servings": plan.servings,
        "completed": plan.completed,
        "completed_at": plan.completed_at.isoformat() if plan.completed_at else None,
        "notes": plan.notes,
    }


def _compute_week_grocery_requirements(db: Session, household_id: int, monday: date, sunday: date) -> dict:
    plans = (
        db.query(MealPlan)
        .options(joinedload(MealPlan.recipe).joinedload(Recipe.ingredients))
        .filter(
            MealPlan.household_id == household_id,
            MealPlan.plan_date >= monday,
            MealPlan.plan_date <= sunday,
            MealPlan.completed == False,  # noqa: E712
        )
        .all()
    )
    pantry = db.query(Ingredient).filter(
        Ingredient.household_id == household_id,
        Ingredient.status == "available",
        Ingredient.quantity > 0,
    ).all()

    aggregated: dict[tuple[str, str], dict] = {}
    for plan in plans:
        if not plan.recipe:
            continue
        scale = plan.servings / max(plan.recipe.servings, 1)
        for ing in plan.recipe.ingredients:
            if ing.is_optional:
                continue
            norm = ing.normalized_name or normalize_ingredient_name(ing.ingredient_name)
            key = (norm, ing.unit.lower())
            qty = round(ing.quantity * scale, 2)
            if key not in aggregated:
                aggregated[key] = {
                    "ingredient_name": ing.ingredient_name,
                    "normalized_name": norm,
                    "required_quantity": qty,
                    "unit": ing.unit,
                    "recipes": [plan.recipe.title],
                }
            else:
                aggregated[key]["required_quantity"] = round(aggregated[key]["required_quantity"] + qty, 2)
                if plan.recipe.title not in aggregated[key]["recipes"]:
                    aggregated[key]["recipes"].append(plan.recipe.title)

    pantry_by_norm: dict[str, list[Ingredient]] = {}
    for p in pantry:
        pantry_by_norm.setdefault(p.normalized_name, []).append(p)

    available_items = []
    missing_items = []
    for entry in aggregated.values():
        norm = entry["normalized_name"]
        avail_qty = 0.0
        for p in pantry_by_norm.get(norm, []):
            conv = convert_quantity(p.quantity, p.unit, entry["unit"], entry["ingredient_name"])
            avail_qty += entry["required_quantity"] if conv is None else conv

        avail_qty = round(avail_qty, 2)
        if avail_qty >= entry["required_quantity"] * 0.99:
            available_items.append({**entry, "available_quantity": avail_qty, "status": "available"})
        else:
            deficit = round(max(0.01, entry["required_quantity"] - avail_qty), 2)
            missing_items.append({
                **entry,
                "available_quantity": avail_qty,
                "missing_quantity": deficit,
                "status": "partial" if avail_qty > 0 else "missing",
            })

    return {
        "week_start": monday.isoformat(),
        "week_end": sunday.isoformat(),
        "available_ingredients": available_items,
        "missing_ingredients": missing_items,
    }


@router.get("")
def list_meal_plans(
    week_start: date | None = Query(default=None),
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    monday, sunday = _get_week_bounds(week_start)
    plans = (
        db.query(MealPlan)
        .options(joinedload(MealPlan.recipe))
        .filter(
            MealPlan.household_id == household.id,
            MealPlan.plan_date >= monday,
            MealPlan.plan_date <= sunday,
        )
        .order_by(MealPlan.plan_date.asc(), MealPlan.meal_slot.asc())
        .all()
    )
    days = [
        {
            "date": (monday + timedelta(days=i)).isoformat(),
            "day_of_week": (monday + timedelta(days=i)).strftime("%A"),
        }
        for i in range(7)
    ]
    return {
        "week_start": monday.isoformat(),
        "week_end": sunday.isoformat(),
        "days": days,
        "plans": [_serialize_plan(p) for p in plans],
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def create_meal_plan(
    payload: MealPlanCreate,
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    recipe = None
    if payload.recipe_id is not None:
        recipe = db.query(Recipe).filter(Recipe.id == payload.recipe_id).first()
        if not recipe:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Selected recipe not found.")
    elif not payload.custom_meal_name.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Choose a recipe or enter a custom meal name.")

    plan = MealPlan(
        household_id=household.id,
        plan_date=payload.plan_date,
        day_of_week=payload.plan_date.strftime("%A"),
        meal_slot=payload.meal_slot,
        recipe_id=payload.recipe_id,
        custom_meal_name=payload.custom_meal_name.strip(),
        servings=payload.servings,
        notes=payload.notes.strip(),
    )
    db.add(plan)
    db.flush()

    label = recipe.title if recipe else plan.custom_meal_name
    db.add(ActivityLog(
        household_id=household.id,
        user_id=user.id,
        actor_name=user.full_name,
        event_type="meal_planned",
        entity_type="meal_plan",
        entity_id=plan.id,
        summary=f"Planned {label} for {plan.day_of_week} {plan.meal_slot} ({plan.plan_date.isoformat()})",
    ))
    db.commit()
    plan = db.query(MealPlan).options(joinedload(MealPlan.recipe)).filter(MealPlan.id == plan.id).first()
    return _serialize_plan(plan)


@router.patch("/{plan_id}")
def update_meal_plan(
    plan_id: int,
    payload: MealPlanUpdate,
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    plan = (
        db.query(MealPlan)
        .options(joinedload(MealPlan.recipe).joinedload(Recipe.ingredients))
        .filter(MealPlan.id == plan_id, MealPlan.household_id == household.id)
        .first()
    )
    if not plan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Meal plan entry not found.")

    was_completed = plan.completed
    if payload.plan_date is not None:
        plan.plan_date = payload.plan_date
        plan.day_of_week = payload.plan_date.strftime("%A")
    if payload.meal_slot is not None:
        plan.meal_slot = payload.meal_slot
    if payload.recipe_id is not None:
        recipe = db.query(Recipe).filter(Recipe.id == payload.recipe_id).first()
        if not recipe:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found.")
        plan.recipe_id = payload.recipe_id
    if payload.custom_meal_name is not None:
        plan.custom_meal_name = payload.custom_meal_name.strip()
    if payload.servings is not None:
        plan.servings = payload.servings
    if payload.notes is not None:
        plan.notes = payload.notes.strip()
    if payload.completed is not None:
        plan.completed = payload.completed
        plan.completed_at = datetime.now(timezone.utc) if payload.completed else None

    if payload.completed is True and not was_completed and payload.deduct_inventory and plan.recipe:
        cook_recipe_and_deduct(db, household.id, plan.recipe, user, plan.servings, deduct_inventory=True)
    else:
        db.commit()

    plan = db.query(MealPlan).options(joinedload(MealPlan.recipe)).filter(MealPlan.id == plan.id).first()
    return _serialize_plan(plan)


@router.post("/{plan_id}/toggle-complete")
def toggle_meal_plan_complete(
    plan_id: int,
    deduct_inventory: bool = Query(default=False),
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    plan = (
        db.query(MealPlan)
        .options(joinedload(MealPlan.recipe).joinedload(Recipe.ingredients))
        .filter(MealPlan.id == plan_id, MealPlan.household_id == household.id)
        .first()
    )
    if not plan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Meal plan not found.")

    plan.completed = not plan.completed
    plan.completed_at = datetime.now(timezone.utc) if plan.completed else None
    if plan.completed and deduct_inventory and plan.recipe:
        cook_recipe_and_deduct(db, household.id, plan.recipe, user, plan.servings, deduct_inventory=True)
    else:
        db.commit()
    db.refresh(plan)
    return _serialize_plan(plan)


@router.get("/export/ics")
def export_meal_plan_ics(
    week_start: date | None = Query(default=None),
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Export Monday-Sunday meal plan as a standard iCalendar (.ics) file."""
    household, _ = get_active_household_membership(user, db, household_id)
    monday, sunday = _get_week_bounds(week_start)
    plans = (
        db.query(MealPlan)
        .options(joinedload(MealPlan.recipe))
        .filter(
            MealPlan.household_id == household.id,
            MealPlan.plan_date >= monday,
            MealPlan.plan_date <= sunday,
        )
        .order_by(MealPlan.plan_date.asc())
        .all()
    )
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//SmartPantry//MealPlanner//EN"]
    for p in plans:
        title = p.recipe.title if p.recipe else p.custom_meal_name
        dt = p.plan_date.strftime("%Y%m%d")
        lines.extend([
            "BEGIN:VEVENT",
            f"UID:smartpantry-meal-{p.id}@local",
            f"DTSTART;VALUE=DATE:{dt}",
            f"SUMMARY:{p.meal_slot.capitalize()}: {title} ({p.servings} servings)",
            "END:VEVENT",
        ])
    lines.append("END:VCALENDAR")
    return Response(
        content="\r\n".join(lines) + "\r\n",
        media_type="text/calendar",
        headers={"Content-Disposition": f'attachment; filename="smartpantry_meals_{monday.isoformat()}.ics"'},
    )


@router.delete("/clear-week")
def clear_week_plans(
    week_start: date | None = Query(default=None),
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete uncompleted planned meals within the specified week."""
    household, _ = get_active_household_membership(user, db, household_id)
    monday, sunday = _get_week_bounds(week_start)
    removed = (
        db.query(MealPlan)
        .filter(
            MealPlan.household_id == household.id,
            MealPlan.plan_date >= monday,
            MealPlan.plan_date <= sunday,
            MealPlan.completed == False,  # noqa: E712
        )
        .delete()
    )
    db.commit()
    return {"message": f"Cleared {removed} pending meal(s) for week {monday.isoformat()}.", "cleared_count": removed}


@router.delete("/{plan_id}")
def delete_meal_plan(
    plan_id: int,
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    plan = db.query(MealPlan).filter(MealPlan.id == plan_id, MealPlan.household_id == household.id).first()
    if not plan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Meal plan not found.")
    db.delete(plan)
    db.commit()
    return {"message": "Meal plan removed."}


@router.post("/duplicate-week")
def duplicate_week(
    payload: DuplicateWeekRequest,
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    src_mon, src_sun = _get_week_bounds(payload.source_week_start)
    tgt_mon, _ = _get_week_bounds(payload.target_week_start)
    offset_days = (tgt_mon - src_mon).days

    source_plans = (
        db.query(MealPlan)
        .filter(
            MealPlan.household_id == household.id,
            MealPlan.plan_date >= src_mon,
            MealPlan.plan_date <= src_sun,
        )
        .all()
    )
    created = 0
    for p in source_plans:
        new_date = p.plan_date + timedelta(days=offset_days)
        db.add(MealPlan(
            household_id=household.id,
            plan_date=new_date,
            day_of_week=new_date.strftime("%A"),
            meal_slot=p.meal_slot,
            recipe_id=p.recipe_id,
            custom_meal_name=p.custom_meal_name,
            servings=p.servings,
            notes=p.notes,
            completed=False,
        ))
        created += 1

    db.add(ActivityLog(
        household_id=household.id,
        user_id=user.id,
        actor_name=user.full_name,
        event_type="meal_plan_duplicated",
        entity_type="meal_plan",
        summary=f"Duplicated {created} meals from {src_mon.isoformat()} to {tgt_mon.isoformat()}",
    ))
    db.commit()
    return {"message": f"Duplicated {created} meals to week starting {tgt_mon.isoformat()}.", "copied_count": created}


@router.get("/grocery-requirements")
def get_week_grocery_requirements(
    week_start: date | None = Query(default=None),
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    monday, sunday = _get_week_bounds(week_start)
    return _compute_week_grocery_requirements(db, household.id, monday, sunday)


@router.post("/sync-missing-to-grocery")
def sync_missing_to_grocery(
    week_start: date | None = Query(default=None),
    grocery_list_id: int | None = Query(default=None),
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    monday, sunday = _get_week_bounds(week_start)
    reqs = _compute_week_grocery_requirements(db, household.id, monday, sunday)

    glist = None
    if grocery_list_id:
        glist = db.query(GroceryList).filter(GroceryList.id == grocery_list_id, GroceryList.household_id == household.id).first()
    if not glist:
        glist = db.query(GroceryList).filter(GroceryList.household_id == household.id).order_by(GroceryList.id.asc()).first()
    if not glist:
        glist = GroceryList(household_id=household.id, name="Weekly Household Groceries", is_active=True)
        db.add(glist)
        db.flush()

    added = 0
    merged = 0
    for missing in reqs["missing_ingredients"]:
        norm = missing["normalized_name"]
        existing = db.query(GroceryItem).filter(
            GroceryItem.grocery_list_id == glist.id,
            GroceryItem.normalized_name == norm,
            GroceryItem.purchased == False,  # noqa: E712
        ).first()
        if existing and existing.unit.lower() == missing["unit"].lower():
            existing.quantity = round(existing.quantity + missing["missing_quantity"], 2)
            existing.estimated_price = estimate_item_value(existing.quantity, existing.unit, existing.category, 0.0)
            merged += 1
        else:
            qty = missing["missing_quantity"]
            db.add(GroceryItem(
                grocery_list_id=glist.id,
                household_id=household.id,
                name=missing["ingredient_name"],
                normalized_name=norm,
                category="Other",
                quantity=qty,
                unit=missing["unit"],
                estimated_price=estimate_item_value(qty, missing["unit"], "Other", 0.0),
                source_type="meal_plan",
                source_ref=f"Week {monday.isoformat()}",
            ))
            added += 1

    db.add(ActivityLog(
        household_id=household.id,
        user_id=user.id,
        actor_name=user.full_name,
        event_type="grocery_synced_from_meal_plan",
        entity_type="meal_plan",
        summary=f"Synced weekly meal plan groceries ({added} added, {merged} merged)",
    ))
    db.commit()
    return {
        "message": f"Added {added} missing ingredients and merged {merged} items into {glist.name}.",
        "added_count": added,
        "merged_count": merged,
    }


@router.get("/suggestions")
def meal_plan_suggestions(
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    pantry = db.query(Ingredient).filter(
        Ingredient.household_id == household.id,
        Ingredient.status == "available",
        Ingredient.quantity > 0,
    ).all()
    recipes = db.query(Recipe).options(joinedload(Recipe.ingredients), joinedload(Recipe.instructions)).all()
    evaluated = [evaluate_recipe_match(r, pantry) for r in recipes]
    evaluated.sort(key=lambda r: (r["uses_expiring_ingredients"], r["is_fully_available"], r["recommendation_score"]), reverse=True)
    return {"suggestions": evaluated[:8]}


@router.post("/copy-day")
def copy_day_plans(
    source_date: date = Query(...),
    target_date: date = Query(...),
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Copy all planned meals from source_date onto target_date."""
    household, _ = get_active_household_membership(user, db, household_id)
    source_plans = (
        db.query(MealPlan)
        .filter(MealPlan.household_id == household.id, MealPlan.plan_date == source_date)
        .all()
    )
    copied = 0
    for p in source_plans:
        db.add(MealPlan(
            household_id=household.id,
            plan_date=target_date,
            day_of_week=target_date.strftime("%A"),
            meal_slot=p.meal_slot,
            recipe_id=p.recipe_id,
            custom_meal_name=p.custom_meal_name,
            servings=p.servings,
            notes=p.notes,
            completed=False,
        ))
        copied += 1

    db.add(ActivityLog(
        household_id=household.id,
        user_id=user.id,
        actor_name=user.full_name,
        event_type="meal_plan_day_copied",
        entity_type="meal_plan",
        summary=f"Copied {copied} planned meal(s) from {source_date.isoformat()} to {target_date.isoformat()}",
    ))
    db.commit()
    return {"message": f"Copied {copied} meal(s) to {target_date.isoformat()}.", "copied_count": copied}


@router.get("/week-summary")
def get_week_summary(
    week_start: date | None = Query(default=None),
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return completion, cuisine diversity, servings, and estimated cooking time for the week."""
    household, _ = get_active_household_membership(user, db, household_id)
    monday, sunday = _get_week_bounds(week_start)
    plans = (
        db.query(MealPlan)
        .options(joinedload(MealPlan.recipe))
        .filter(
            MealPlan.household_id == household.id,
            MealPlan.plan_date >= monday,
            MealPlan.plan_date <= sunday,
        )
        .all()
    )
    total = len(plans)
    completed = sum(1 for p in plans if p.completed)
    cuisines = sorted({p.recipe.cuisine for p in plans if p.recipe})
    total_servings = sum(p.servings for p in plans)
    total_cook_minutes = sum((p.recipe.prep_time_minutes + p.recipe.cook_time_minutes) for p in plans if p.recipe)

    return {
        "week_start": monday.isoformat(),
        "total_meals": total,
        "completed_meals": completed,
        "completion_percentage": round((completed / total) * 100, 1) if total > 0 else 0.0,
        "unique_cuisines": cuisines,
        "total_servings": total_servings,
        "estimated_total_minutes": total_cook_minutes,
    }


@router.post("/auto-fill")
def auto_fill_open_dinners(
    week_start: date | None = Query(default=None),
    meal_slot: str = Query(default="dinner", pattern="^(breakfast|lunch|snacks|dinner)$"),
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Automatically assign top pantry-matched and expiring-rescue recipes to open slots in the week."""
    household, _ = get_active_household_membership(user, db, household_id)
    monday, sunday = _get_week_bounds(week_start)

    existing = (
        db.query(MealPlan)
        .filter(
            MealPlan.household_id == household.id,
            MealPlan.plan_date >= monday,
            MealPlan.plan_date <= sunday,
            MealPlan.meal_slot == meal_slot,
        )
        .all()
    )
    occupied_dates = {p.plan_date for p in existing}

    pantry = db.query(Ingredient).filter(
        Ingredient.household_id == household.id,
        Ingredient.status == "available",
        Ingredient.quantity > 0,
    ).all()
    recipes = db.query(Recipe).options(joinedload(Recipe.ingredients), joinedload(Recipe.instructions)).all()
    evaluated = [evaluate_recipe_match(r, pantry) for r in recipes]
    evaluated.sort(
        key=lambda r: (r["uses_expiring_ingredients"], r["is_fully_available"], r["recommendation_score"]),
        reverse=True,
    )

    if not evaluated:
        return {"message": "No recipes available for auto-fill.", "added_count": 0}

    added = 0
    for i in range(7):
        day_date = monday + timedelta(days=i)
        if day_date in occupied_dates:
            continue
        pick = evaluated[added % len(evaluated)]
        db.add(MealPlan(
            household_id=household.id,
            plan_date=day_date,
            day_of_week=day_date.strftime("%A"),
            meal_slot=meal_slot,
            recipe_id=pick["id"],
            servings=pick["base_servings"],
            notes="Auto-filled from pantry match",
        ))
        added += 1

    db.add(ActivityLog(
        household_id=household.id,
        user_id=user.id,
        actor_name=user.full_name,
        event_type="meal_plan_autofilled",
        entity_type="meal_plan",
        summary=f"Auto-filled {added} open {meal_slot} slot(s) for week {monday.isoformat()}",
    ))
    db.commit()
    return {"message": f"Auto-filled {added} open {meal_slot} slot(s).", "added_count": added}
