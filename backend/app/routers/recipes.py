import re
import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import (
    ActivityLog,
    FavouriteRecipe,
    GroceryItem,
    GroceryList,
    Ingredient,
    Recipe,
    RecipeIngredient,
    RecipeInstruction,
    User,
)
from app.schemas import AddMissingToGroceryRequest, CookRecipeRequest, RecipeCreate, RecipeUpdate
from app.security import get_active_household_membership, get_current_user
from app.services.intelligence import estimate_item_value, normalize_ingredient_name
from app.services.recipe_engine import cook_recipe_and_deduct, evaluate_recipe_match


router = APIRouter(prefix="/api/recipes", tags=["Recipes"])


@router.get("")
def list_recipes(
    search: str = Query(default=""),
    cuisine: str = Query(default="All"),
    meal_type: str = Query(default="All"),
    difficulty: str = Query(default="All"),
    dietary: str = Query(default="All"),
    max_prep_time: int | None = Query(default=None, ge=1),
    max_total_time: int | None = Query(default=None, ge=1),
    sort_by: str = Query(default="recommended"),
    match_tier: str = Query(default="all"),
    favourites_only: bool = Query(default=False),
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
    fav_ids = {
        f.recipe_id
        for f in db.query(FavouriteRecipe).filter(
            FavouriteRecipe.household_id == household.id,
            FavouriteRecipe.user_id == user.id,
        ).all()
    }

    recipes = (
        db.query(Recipe)
        .options(joinedload(Recipe.ingredients), joinedload(Recipe.instructions))
        .all()
    )

    cook_rows = (
        db.query(ActivityLog.entity_id)
        .filter(
            ActivityLog.household_id == household.id,
            ActivityLog.event_type == "recipe_cooked",
            ActivityLog.entity_id.is_not(None),
        )
        .all()
    )
    cook_counts: dict[int, int] = {}
    for (rid,) in cook_rows:
        cook_counts[rid] = cook_counts.get(rid, 0) + 1

    evaluated = []
    for r in recipes:
        m = evaluate_recipe_match(r, pantry, fav_ids)
        m["cook_history_count"] = cook_counts.get(r.id, 0)
        evaluated.append(m)

    # Collect filter metadata before filtering
    cuisines = sorted({r["cuisine"] for r in evaluated})
    meal_types = sorted({r["meal_type"] for r in evaluated})
    dietary_options = sorted({tag for r in evaluated for tag in r["dietary_tags"]})

    filtered = []
    q = search.strip().lower()
    for r in evaluated:
        if cuisine != "All" and r["cuisine"].lower() != cuisine.lower():
            continue
        if meal_type != "All" and r["meal_type"].lower() != meal_type.lower():
            continue
        if difficulty != "All" and r["difficulty"].lower() != difficulty.lower():
            continue
        if dietary != "All" and dietary.strip().lower() not in [t.lower() for t in r["dietary_tags"]]:
            continue
        if max_prep_time is not None and r["prep_time_minutes"] > max_prep_time:
            continue
        if max_total_time is not None and r["total_time_minutes"] > max_total_time:
            continue
        if favourites_only and not r["is_favourite"]:
            continue
        if match_tier == "ready" and not r["is_fully_available"]:
            continue
        if match_tier == "expiring" and not r["uses_expiring_ingredients"]:
            continue
        if match_tier == "missing" and r["is_fully_available"]:
            continue
        if q:
            in_title = q in r["title"].lower() or q in r["description"].lower()
            in_ing = any(q in ing["ingredient_name"].lower() for ing in r["ingredients"])
            if not (in_title or in_ing):
                continue
        filtered.append(r)

    if sort_by == "fastest":
        filtered.sort(key=lambda r: (r["total_time_minutes"], -r["availability_percentage"]))
    elif sort_by == "fewest_missing":
        filtered.sort(key=lambda r: (r["missing_count"], -r["availability_percentage"]))
    elif sort_by == "highest_match":
        filtered.sort(key=lambda r: (r["availability_percentage"], -r["missing_count"]), reverse=True)
    else:
        filtered.sort(
            key=lambda r: (
                r["is_fully_available"],
                r["uses_expiring_ingredients"],
                r["recommendation_score"],
                -r["missing_count"],
            ),
            reverse=True,
        )

    return {
        "recipes": filtered,
        "summary": {
            "total": len(evaluated),
            "ready_count": sum(1 for r in evaluated if r["is_fully_available"]),
            "expiring_rescue_count": sum(1 for r in evaluated if r["uses_expiring_ingredients"]),
            "favourites_count": sum(1 for r in evaluated if r["is_favourite"]),
        },
        "facets": {
            "cuisines": cuisines,
            "meal_types": meal_types,
            "dietary_options": dietary_options,
        },
    }


@router.get("/{recipe_id}")
def get_recipe_detail(
    recipe_id: int,
    servings: int | None = Query(default=None, ge=1, le=50),
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    recipe = (
        db.query(Recipe)
        .options(joinedload(Recipe.ingredients), joinedload(Recipe.instructions))
        .filter(Recipe.id == recipe_id)
        .first()
    )
    if not recipe:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found.")
    pantry = db.query(Ingredient).filter(
        Ingredient.household_id == household.id,
        Ingredient.status == "available",
        Ingredient.quantity > 0,
    ).all()
    fav_ids = {
        f.recipe_id
        for f in db.query(FavouriteRecipe).filter(
            FavouriteRecipe.household_id == household.id,
            FavouriteRecipe.user_id == user.id,
        ).all()
    }
    return evaluate_recipe_match(recipe, pantry, fav_ids, servings_override=servings)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_recipe(
    payload: RecipeCreate,
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    cleaned_title = payload.title.strip()
    existing = db.query(Recipe).filter(
        Recipe.household_id == household.id,
        Recipe.title.ilike(cleaned_title),
    ).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"A household recipe named '{cleaned_title}' already exists.",
        )
    base_slug = re.sub(r"[^a-z0-9]+", "-", payload.title.lower()).strip("-") or "custom-recipe"
    slug = f"{base_slug}-{uuid.uuid4().hex[:6]}"
    recipe = Recipe(
        household_id=household.id,
        title=payload.title.strip(),
        slug=slug,
        description=payload.description.strip(),
        cuisine=payload.cuisine.strip(),
        meal_type=payload.meal_type.strip(),
        difficulty=payload.difficulty,
        prep_time_minutes=payload.prep_time_minutes,
        cook_time_minutes=payload.cook_time_minutes,
        servings=payload.servings,
        dietary_tags=payload.dietary_tags,
        is_starter=False,
        created_by=user.id,
    )
    db.add(recipe)
    db.flush()

    for ing in payload.ingredients:
        db.add(RecipeIngredient(
            recipe_id=recipe.id,
            ingredient_name=ing.ingredient_name.strip(),
            normalized_name=normalize_ingredient_name(ing.ingredient_name),
            quantity=ing.quantity,
            unit=ing.unit.strip(),
            is_optional=ing.is_optional,
            substitutes=ing.substitutes,
        ))
    for step in payload.instructions:
        db.add(RecipeInstruction(
            recipe_id=recipe.id,
            step_number=step.step_number,
            instruction_text=step.instruction_text.strip(),
            duration_minutes=step.duration_minutes,
        ))
    db.add(ActivityLog(
        household_id=household.id,
        user_id=user.id,
        actor_name=user.full_name,
        event_type="recipe_created",
        entity_type="recipe",
        entity_id=recipe.id,
        summary=f"Created custom recipe '{recipe.title}'",
    ))
    db.commit()

    pantry = db.query(Ingredient).filter(Ingredient.household_id == household.id, Ingredient.status == "available").all()
    recipe = db.query(Recipe).options(joinedload(Recipe.ingredients), joinedload(Recipe.instructions)).filter(Recipe.id == recipe.id).first()
    return evaluate_recipe_match(recipe, pantry, set())


@router.patch("/{recipe_id}")
def update_custom_recipe(
    recipe_id: int,
    payload: RecipeUpdate,
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    recipe = db.query(Recipe).filter(Recipe.id == recipe_id).first()
    if not recipe:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found.")
    if recipe.is_starter or recipe.household_id != household.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Built-in starter recipes cannot be modified.")

    updates = payload.model_dump(exclude_unset=True)
    for k, v in updates.items():
        if isinstance(v, str):
            setattr(recipe, k, v.strip())
        else:
            setattr(recipe, k, v)
    db.commit()
    pantry = db.query(Ingredient).filter(Ingredient.household_id == household.id, Ingredient.status == "available").all()
    recipe = db.query(Recipe).options(joinedload(Recipe.ingredients), joinedload(Recipe.instructions)).filter(Recipe.id == recipe.id).first()
    return evaluate_recipe_match(recipe, pantry, set())


@router.delete("/{recipe_id}")
def delete_custom_recipe(
    recipe_id: int,
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a custom household recipe while protecting built-in starter recipes."""
    household, _ = get_active_household_membership(user, db, household_id)
    recipe = db.query(Recipe).filter(Recipe.id == recipe_id).first()
    if not recipe:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found.")
    if recipe.is_starter or recipe.household_id != household.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Built-in starter recipes cannot be deleted.")

    title = recipe.title
    db.delete(recipe)
    db.add(ActivityLog(
        household_id=household.id,
        user_id=user.id,
        actor_name=user.full_name,
        event_type="recipe_deleted",
        entity_type="recipe",
        entity_id=recipe_id,
        summary=f"Deleted custom recipe '{title}'",
    ))
    db.commit()
    return {"message": f"Deleted custom recipe '{title}'."}


@router.post("/{recipe_id}/favourite")
def toggle_favourite(
    recipe_id: int,
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    recipe = db.query(Recipe).filter(Recipe.id == recipe_id).first()
    if not recipe:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found.")

    existing = db.query(FavouriteRecipe).filter(
        FavouriteRecipe.household_id == household.id,
        FavouriteRecipe.user_id == user.id,
        FavouriteRecipe.recipe_id == recipe_id,
    ).first()
    if existing:
        db.delete(existing)
        db.commit()
        return {"recipe_id": recipe_id, "is_favourite": False}

    db.add(FavouriteRecipe(household_id=household.id, user_id=user.id, recipe_id=recipe_id))
    db.commit()
    return {"recipe_id": recipe_id, "is_favourite": True}


@router.post("/{recipe_id}/cook")
def cook_recipe(
    recipe_id: int,
    payload: CookRecipeRequest,
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    recipe = (
        db.query(Recipe)
        .options(joinedload(Recipe.ingredients))
        .filter(Recipe.id == recipe_id)
        .first()
    )
    if not recipe:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found.")
    return cook_recipe_and_deduct(
        db=db,
        household_id=household.id,
        recipe=recipe,
        user=user,
        servings=payload.servings,
        deduct_inventory=payload.deduct_inventory,
    )


@router.post("/{recipe_id}/add-missing-to-grocery")
def add_missing_to_grocery(
    recipe_id: int,
    payload: AddMissingToGroceryRequest,
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    recipe = (
        db.query(Recipe)
        .options(joinedload(Recipe.ingredients), joinedload(Recipe.instructions))
        .filter(Recipe.id == recipe_id)
        .first()
    )
    if not recipe:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found.")

    pantry = db.query(Ingredient).filter(
        Ingredient.household_id == household.id,
        Ingredient.status == "available",
        Ingredient.quantity > 0,
    ).all()
    evaluated = evaluate_recipe_match(recipe, pantry, servings_override=payload.servings)

    glist = None
    if payload.grocery_list_id:
        glist = db.query(GroceryList).filter(
            GroceryList.id == payload.grocery_list_id,
            GroceryList.household_id == household.id,
        ).first()
    if not glist:
        glist = db.query(GroceryList).filter(
            GroceryList.household_id == household.id,
            GroceryList.is_active == True,  # noqa: E712
        ).first()
    if not glist:
        glist = GroceryList(household_id=household.id, name="Weekly Household Groceries", is_active=True)
        db.add(glist)
        db.flush()

    added_count = 0
    merged_count = 0
    for missing in evaluated["missing_ingredients"]:
        if missing["is_optional"]:
            continue
        norm = normalize_ingredient_name(missing["ingredient_name"])
        existing = db.query(GroceryItem).filter(
            GroceryItem.grocery_list_id == glist.id,
            GroceryItem.normalized_name == norm,
            GroceryItem.purchased == False,  # noqa: E712
        ).first()
        if existing and existing.unit.lower() == missing["unit"].lower():
            existing.quantity = round(existing.quantity + missing["missing_quantity"], 2)
            existing.estimated_price = estimate_item_value(existing.quantity, existing.unit, existing.category, 0.0)
            merged_count += 1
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
                source_type="recipe",
                source_ref=recipe.title,
            ))
            added_count += 1

    db.add(ActivityLog(
        household_id=household.id,
        user_id=user.id,
        actor_name=user.full_name,
        event_type="grocery_added_from_recipe",
        entity_type="recipe",
        entity_id=recipe.id,
        summary=f"Added {added_count} missing items (merged {merged_count}) from '{recipe.title}' to grocery list",
    ))
    db.commit()
    return {
        "message": f"Added {added_count} items and merged {merged_count} existing items into {glist.name}.",
        "added_count": added_count,
        "merged_count": merged_count,
        "grocery_list_id": glist.id,
    }
