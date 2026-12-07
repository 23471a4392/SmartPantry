from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    ActivityLog,
    CustomCategory,
    CustomUnit,
    FoodWasteRecord,
    GroceryItem,
    GroceryList,
    Household,
    HouseholdMember,
    Ingredient,
    InventoryTransaction,
    MealPlan,
    Recipe,
    RecipeIngredient,
    User,
)
from app.schemas import (
    CustomCategoryCreate,
    CustomUnitCreate,
    HouseholdCreate,
    HouseholdUpdate,
    MemberInviteRequest,
    MemberRoleUpdate,
)
from app.security import get_active_household_membership, get_current_user, require_household_owner
from app.seed import seed_household_defaults
from app.services.expiry_service import classify_expiry


router = APIRouter(tags=["Household, Settings & Search"])


@router.get("/api/households/summary")
def get_household_summary(
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return household inventory counts and per-member kitchen activity totals."""
    household, _ = get_active_household_membership(user, db, household_id)
    available_ingredients = db.query(Ingredient).filter(
        Ingredient.household_id == household.id,
        Ingredient.status == "available",
        Ingredient.quantity > 0,
    ).count()
    pending_groceries = db.query(GroceryItem).filter(
        GroceryItem.household_id == household.id,
        GroceryItem.purchased == False,  # noqa: E712
    ).count()
    planned_meals = db.query(MealPlan).filter(
        MealPlan.household_id == household.id,
        MealPlan.completed == False,  # noqa: E712
    ).count()

    members = db.query(HouseholdMember).filter(HouseholdMember.household_id == household.id).all()
    logs = db.query(ActivityLog).filter(ActivityLog.household_id == household.id).all()

    member_stats = []
    for m in members:
        m_logs = [l for l in logs if l.actor_name == m.display_name]
        member_stats.append({
            "member_id": m.id,
            "display_name": m.display_name,
            "role": m.role,
            "total_actions": len(m_logs),
            "recipes_cooked": sum(1 for l in m_logs if l.event_type == "recipe_cooked"),
        })

    return {
        "household_id": household.id,
        "available_ingredients": available_ingredients,
        "pending_groceries": pending_groceries,
        "planned_meals": planned_meals,
        "member_contributions": member_stats,
    }


@router.get("/api/households/current")
def get_current_household(
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, membership = get_active_household_membership(user, db, household_id)
    members = db.query(HouseholdMember).filter(HouseholdMember.household_id == household.id).order_by(HouseholdMember.id.asc()).all()
    return {
        "household": {
            "id": household.id,
            "name": household.name,
            "description": household.description,
            "dietary_preferences": household.dietary_preferences or [],
            "default_currency": household.default_currency,
            "low_stock_threshold": household.low_stock_threshold,
            "expiry_warning_days": household.expiry_warning_days,
            "created_at": household.created_at.isoformat(),
        },
        "current_user_role": membership.role,
        "members": [
            {
                "id": m.id,
                "user_id": m.user_id,
                "display_name": m.display_name,
                "email": m.email,
                "role": m.role,
                "joined_at": m.joined_at.isoformat(),
            }
            for m in members
        ],
    }


@router.post("/api/households", status_code=status.HTTP_201_CREATED)
def create_household(
    payload: HouseholdCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household = Household(
        name=payload.name.strip(),
        description=payload.description.strip(),
        dietary_preferences=payload.dietary_preferences,
        default_currency=payload.default_currency.upper(),
        created_by=user.id,
    )
    db.add(household)
    db.flush()
    db.add(HouseholdMember(
        household_id=household.id,
        user_id=user.id,
        display_name=user.full_name,
        email=user.email,
        role="owner",
    ))
    db.commit()
    seed_household_defaults(db, household.id)
    db.add(ActivityLog(
        household_id=household.id,
        user_id=user.id,
        actor_name=user.full_name,
        event_type="household_created",
        entity_type="household",
        entity_id=household.id,
        summary=f"Created household '{household.name}'",
    ))
    db.commit()
    return {"id": household.id, "name": household.name}


@router.patch("/api/households/current")
def update_household(
    payload: HouseholdUpdate,
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, membership = get_active_household_membership(user, db, household_id)
    require_household_owner(membership)

    updates = payload.model_dump(exclude_unset=True)
    for k, v in updates.items():
        if isinstance(v, str):
            setattr(household, k, v.strip())
        else:
            setattr(household, k, v)
    db.add(ActivityLog(
        household_id=household.id,
        user_id=user.id,
        actor_name=user.full_name,
        event_type="household_updated",
        entity_type="household",
        entity_id=household.id,
        summary=f"Updated household profile settings for '{household.name}'",
    ))
    db.commit()
    return {"message": "Household settings updated."}


@router.post("/api/households/members", status_code=status.HTTP_201_CREATED)
def add_household_member(
    payload: MemberInviteRequest,
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, membership = get_active_household_membership(user, db, household_id)
    require_household_owner(membership)

    email = payload.email.strip().lower()
    existing = db.query(HouseholdMember).filter(
        HouseholdMember.household_id == household.id,
        HouseholdMember.email == email,
    ).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This member email is already in the household.")

    linked_user = db.query(User).filter(User.email == email).first()
    new_member = HouseholdMember(
        household_id=household.id,
        user_id=linked_user.id if linked_user else None,
        display_name=payload.display_name.strip(),
        email=email,
        role=payload.role,
    )
    db.add(new_member)
    db.flush()
    db.add(ActivityLog(
        household_id=household.id,
        user_id=user.id,
        actor_name=user.full_name,
        event_type="member_added",
        entity_type="household_member",
        entity_id=new_member.id,
        summary=f"Added {new_member.display_name} ({new_member.role}) to household",
    ))
    db.commit()
    db.refresh(new_member)
    return {
        "id": new_member.id,
        "display_name": new_member.display_name,
        "email": new_member.email,
        "role": new_member.role,
    }


@router.patch("/api/households/members/{member_id}")
def update_member_role(
    member_id: int,
    payload: MemberRoleUpdate,
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, membership = get_active_household_membership(user, db, household_id)
    require_household_owner(membership)

    target = db.query(HouseholdMember).filter(
        HouseholdMember.id == member_id,
        HouseholdMember.household_id == household.id,
    ).first()
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Member not found.")
    if target.role == "owner" and payload.role != "owner":
        owners_count = db.query(HouseholdMember).filter(
            HouseholdMember.household_id == household.id,
            HouseholdMember.role == "owner",
        ).count()
        if owners_count <= 1:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot demote the sole household owner.")

    target.role = payload.role
    db.add(ActivityLog(
        household_id=household.id,
        user_id=user.id,
        actor_name=user.full_name,
        event_type="member_role_updated",
        entity_type="household_member",
        entity_id=target.id,
        summary=f"Changed {target.display_name}'s role to {target.role}",
    ))
    db.commit()
    return {"message": f"Updated {target.display_name} role to {target.role}."}


@router.delete("/api/households/members/{member_id}")
def remove_household_member(
    member_id: int,
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, membership = get_active_household_membership(user, db, household_id)
    require_household_owner(membership)
    target = db.query(HouseholdMember).filter(
        HouseholdMember.id == member_id,
        HouseholdMember.household_id == household.id,
    ).first()
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Member not found.")
    if target.user_id == user.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="You cannot remove yourself.")
    name = target.display_name
    db.delete(target)
    db.commit()
    return {"message": f"Removed {name} from household."}


@router.get("/api/settings/categories")
def list_categories(
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    cats = db.query(CustomCategory).filter(CustomCategory.household_id == household.id).order_by(CustomCategory.id.asc()).all()
    return {"categories": [{"id": c.id, "name": c.name, "icon": c.icon, "color": c.color, "is_default": c.is_default} for c in cats]}


@router.post("/api/settings/categories", status_code=status.HTTP_201_CREATED)
def add_category(
    payload: CustomCategoryCreate,
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, membership = get_active_household_membership(user, db, household_id)
    require_household_owner(membership)
    cat = CustomCategory(
        household_id=household.id,
        name=payload.name.strip(),
        icon=payload.icon.strip(),
        color=payload.color.strip(),
        is_default=False,
    )
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return {"id": cat.id, "name": cat.name, "icon": cat.icon, "color": cat.color, "is_default": False}


@router.delete("/api/settings/categories/{category_id}")
def delete_category(
    category_id: int,
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, membership = get_active_household_membership(user, db, household_id)
    require_household_owner(membership)
    cat = db.query(CustomCategory).filter(CustomCategory.id == category_id, CustomCategory.household_id == household.id).first()
    if not cat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found.")
    if cat.is_default:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Default categories cannot be deleted.")
    db.delete(cat)
    db.commit()
    return {"message": f"Deleted category {cat.name}."}


@router.get("/api/settings/units")
def list_units(
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    units = db.query(CustomUnit).filter(CustomUnit.household_id == household.id).order_by(CustomUnit.id.asc()).all()
    return {
        "units": [
            {
                "id": u.id,
                "name": u.name,
                "abbreviation": u.abbreviation,
                "unit_type": u.unit_type,
                "to_base_factor": u.to_base_factor,
                "is_default": u.is_default,
            }
            for u in units
        ]
    }


@router.post("/api/settings/units", status_code=status.HTTP_201_CREATED)
def add_unit(
    payload: CustomUnitCreate,
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, membership = get_active_household_membership(user, db, household_id)
    require_household_owner(membership)
    unit = CustomUnit(
        household_id=household.id,
        name=payload.name.strip(),
        abbreviation=payload.abbreviation.strip(),
        unit_type=payload.unit_type,
        to_base_factor=payload.to_base_factor,
        is_default=False,
    )
    db.add(unit)
    db.commit()
    db.refresh(unit)
    return {
        "id": unit.id,
        "name": unit.name,
        "abbreviation": unit.abbreviation,
        "unit_type": unit.unit_type,
        "to_base_factor": unit.to_base_factor,
        "is_default": False,
    }


@router.delete("/api/settings/units/{unit_id}")
def delete_unit(
    unit_id: int,
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, membership = get_active_household_membership(user, db, household_id)
    require_household_owner(membership)
    unit = db.query(CustomUnit).filter(CustomUnit.id == unit_id, CustomUnit.household_id == household.id).first()
    if not unit:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Unit not found.")
    if unit.is_default:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Default units cannot be deleted.")
    db.delete(unit)
    db.commit()
    return {"message": f"Deleted unit {unit.name}."}


@router.get("/api/settings/export/json")
def export_household_json_backup(
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Export complete household inventory, groceries, meal plans, and custom definitions (owner only)."""
    household, membership = get_active_household_membership(user, db, household_id)
    require_household_owner(membership)

    ingredients = db.query(Ingredient).filter(Ingredient.household_id == household.id).all()
    groceries = db.query(GroceryItem).filter(GroceryItem.household_id == household.id).all()
    plans = db.query(MealPlan).filter(MealPlan.household_id == household.id).all()
    categories = db.query(CustomCategory).filter(CustomCategory.household_id == household.id).all()
    units = db.query(CustomUnit).filter(CustomUnit.household_id == household.id).all()

    return {
        "exported_at": date.today().isoformat(),
        "household": {
            "id": household.id,
            "name": household.name,
            "description": household.description,
            "dietary_preferences": household.dietary_preferences or [],
            "default_currency": household.default_currency,
        },
        "ingredients": [
            {
                "name": i.name,
                "category": i.category,
                "quantity": i.quantity,
                "unit": i.unit,
                "storage_location": i.storage_location,
                "expiry_date": i.expiry_date.isoformat() if i.expiry_date else None,
                "status": i.status,
            }
            for i in ingredients
        ],
        "grocery_items": [
            {"name": g.name, "category": g.category, "quantity": g.quantity, "unit": g.unit, "purchased": g.purchased}
            for g in groceries
        ],
        "meal_plans": [
            {
                "plan_date": p.plan_date.isoformat(),
                "meal_slot": p.meal_slot,
                "recipe_id": p.recipe_id,
                "custom_meal_name": p.custom_meal_name,
                "servings": p.servings,
                "completed": p.completed,
            }
            for p in plans
        ],
        "custom_categories": [c.name for c in categories],
        "custom_units": [{"name": u.name, "abbreviation": u.abbreviation, "unit_type": u.unit_type} for u in units],
    }


@router.post("/api/settings/clear-household-data")
def clear_household_data(
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, membership = get_active_household_membership(user, db, household_id)
    require_household_owner(membership)
    db.query(MealPlan).filter(MealPlan.household_id == household.id).delete()
    db.query(GroceryItem).filter(GroceryItem.household_id == household.id).delete()
    db.query(FoodWasteRecord).filter(FoodWasteRecord.household_id == household.id).delete()
    db.query(InventoryTransaction).filter(InventoryTransaction.household_id == household.id).delete()
    db.query(Ingredient).filter(Ingredient.household_id == household.id).delete()
    db.add(ActivityLog(
        household_id=household.id,
        user_id=user.id,
        actor_name=user.full_name,
        event_type="household_data_cleared",
        entity_type="household",
        entity_id=household.id,
        summary="Cleared pantry inventory, grocery items, meal plans, and waste records",
    ))
    db.commit()
    return {"message": "Household operational data cleared."}


@router.get("/api/search")
def global_search(
    q: str = Query(min_length=1, max_length=120),
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    term = f"%{q.strip()}%"

    ingredients = (
        db.query(Ingredient)
        .filter(Ingredient.household_id == household.id, Ingredient.name.ilike(term) | Ingredient.brand.ilike(term))
        .limit(8)
        .all()
    )
    recipe_id_hits = {
        row[0]
        for row in db.query(RecipeIngredient.recipe_id)
        .filter(RecipeIngredient.ingredient_name.ilike(term))
        .all()
    }
    recipes = (
        db.query(Recipe)
        .filter(
            Recipe.title.ilike(term)
            | Recipe.cuisine.ilike(term)
            | Recipe.description.ilike(term)
            | Recipe.id.in_(recipe_id_hits)
        )
        .limit(8)
        .all()
    )
    groceries = (
        db.query(GroceryItem)
        .filter(GroceryItem.household_id == household.id, GroceryItem.name.ilike(term))
        .limit(8)
        .all()
    )
    logs = (
        db.query(ActivityLog)
        .filter(ActivityLog.household_id == household.id, ActivityLog.summary.ilike(term))
        .order_by(ActivityLog.created_at.desc())
        .limit(6)
        .all()
    )
    return {
        "total_hits": len(ingredients) + len(recipes) + len(groceries) + len(logs),
        "ingredients": [{"id": i.id, "name": i.name, "category": i.category, "quantity": i.quantity, "unit": i.unit} for i in ingredients],
        "recipes": [{"id": r.id, "title": r.title, "cuisine": r.cuisine, "meal_type": r.meal_type} for r in recipes],
        "groceries": [{"id": g.id, "name": g.name, "purchased": g.purchased, "quantity": g.quantity, "unit": g.unit} for g in groceries],
        "activity": [{"id": a.id, "summary": a.summary, "event_type": a.event_type} for a in logs],
    }


@router.get("/api/notifications")
def get_notifications(
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    today = date.today()
    items = db.query(Ingredient).filter(
        Ingredient.household_id == household.id,
        Ingredient.status == "available",
        Ingredient.quantity > 0,
    ).all()

    notifications = []
    for item in items:
        exp = classify_expiry(item.expiry_date, today=today, warning_days=household.expiry_warning_days)
        if exp["is_expired"]:
            notifications.append({
                "id": f"exp-{item.id}",
                "severity": "critical",
                "title": f"{item.name} is past expiry date",
                "description": f"{exp['status_label']} ({item.quantity:g} {item.unit} in {item.storage_location}). Review or discard.",
                "target_page": "expiry",
                "ingredient_id": item.id,
            })
        elif exp["is_urgent"]:
            notifications.append({
                "id": f"urg-{item.id}",
                "severity": "warning",
                "title": f"{item.name} expiring soon",
                "description": f"{exp['status_label']} ({item.quantity:g} {item.unit}). Find a rescue recipe.",
                "target_page": "expiry",
                "ingredient_id": item.id,
            })
        if item.quantity <= item.min_quantity:
            notifications.append({
                "id": f"low-{item.id}",
                "severity": "info",
                "title": f"Low stock: {item.name}",
                "description": f"Only {item.quantity:g} {item.unit} left (min {item.min_quantity:g}).",
                "target_page": "grocery",
                "ingredient_id": item.id,
            })

    today_meals = db.query(MealPlan).filter(
        MealPlan.household_id == household.id,
        MealPlan.plan_date == today,
        MealPlan.completed == False,  # noqa: E712
    ).all()
    if today_meals:
        notifications.append({
            "id": f"meals-{today.isoformat()}",
            "severity": "info",
            "title": f"{len(today_meals)} planned meal(s) today",
            "description": "Open Weekly Meal Planner to review ingredients or mark meals completed.",
            "target_page": "planner",
        })

    counts_by_severity = {
        "critical": sum(1 for n in notifications if n["severity"] == "critical"),
        "warning": sum(1 for n in notifications if n["severity"] == "warning"),
        "info": sum(1 for n in notifications if n["severity"] == "info"),
    }
    return {
        "notifications": notifications,
        "unread_count": len(notifications),
        "counts_by_severity": counts_by_severity,
    }
