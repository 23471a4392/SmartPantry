from datetime import date, datetime, timezone
from sqlalchemy.orm import Session

from app.models import ActivityLog, FavouriteRecipe, Ingredient, InventoryTransaction, Recipe, User
from app.services.expiry_service import classify_expiry
from app.services.intelligence import (
    convert_quantity,
    estimate_item_value,
    get_substitutions_for,
    normalize_ingredient_name,
)


def classify_prep_speed(total_minutes: int) -> str:
    if total_minutes <= 20:
        return "Quick"
    if total_minutes <= 45:
        return "Everyday"
    return "Slow"


def evaluate_recipe_match(
    recipe: Recipe,
    pantry_items: list[Ingredient],
    favourite_ids: set[int] | None = None,
    servings_override: int | None = None,
    today: date | None = None,
) -> dict:
    ref_today = today or date.today()
    scale = (servings_override / recipe.servings) if (servings_override and recipe.servings > 0) else 1.0

    # Group available pantry items by normalized_name
    pantry_by_norm: dict[str, list[Ingredient]] = {}
    pantry_names: set[str] = set()
    for item in pantry_items:
        if item.status != "available" or item.quantity <= 0:
            continue
        pantry_names.add(item.normalized_name)
        pantry_by_norm.setdefault(item.normalized_name, []).append(item)

    matched_ingredients: list[dict] = []
    missing_ingredients: list[dict] = []
    expiring_ingredients_used: list[dict] = []
    substitution_suggestions: list[dict] = []

    required_count = 0
    satisfied_score = 0.0

    for ing in recipe.ingredients:
        needed_qty = round(ing.quantity * scale, 2)
        norm = ing.normalized_name or normalize_ingredient_name(ing.ingredient_name)
        candidates = pantry_by_norm.get(norm, [])

        available_in_recipe_unit = 0.0
        expiring_match = None
        for p in candidates:
            converted = convert_quantity(p.quantity, p.unit, ing.unit, ing.ingredient_name)
            if converted is None:
                # If units can't convert directly, treat positive stock as partial/present match
                available_in_recipe_unit += needed_qty
            else:
                available_in_recipe_unit += converted

            exp_info = classify_expiry(p.expiry_date, today=ref_today)
            if exp_info["days_remaining"] is not None and exp_info["days_remaining"] <= 7:
                if not expiring_match or exp_info["priority_score"] > expiring_match["priority_score"]:
                    expiring_match = {
                        "ingredient_id": p.id,
                        "name": p.name,
                        "expiry_date": p.expiry_date.isoformat() if p.expiry_date else None,
                        "days_remaining": exp_info["days_remaining"],
                        "indicator_color": exp_info["indicator_color"],
                        "priority_score": exp_info["priority_score"],
                    }

        if not ing.is_optional:
            required_count += 1

        if available_in_recipe_unit >= needed_qty * 0.99 and len(candidates) > 0:
            if not ing.is_optional:
                satisfied_score += 1.0
            matched_ingredients.append({
                "ingredient_name": ing.ingredient_name,
                "required_quantity": needed_qty,
                "unit": ing.unit,
                "available_quantity": round(available_in_recipe_unit, 2),
                "is_optional": ing.is_optional,
                "status": "available",
            })
            if expiring_match:
                expiring_ingredients_used.append(expiring_match)
        elif available_in_recipe_unit > 0 and len(candidates) > 0:
            ratio = min(1.0, available_in_recipe_unit / max(needed_qty, 0.01))
            if not ing.is_optional:
                satisfied_score += ratio * 0.7
            deficit = round(max(0.01, needed_qty - available_in_recipe_unit), 2)
            matched_ingredients.append({
                "ingredient_name": ing.ingredient_name,
                "required_quantity": needed_qty,
                "unit": ing.unit,
                "available_quantity": round(available_in_recipe_unit, 2),
                "is_optional": ing.is_optional,
                "status": "partial",
            })
            missing_ingredients.append({
                "ingredient_name": ing.ingredient_name,
                "required_quantity": needed_qty,
                "missing_quantity": deficit,
                "unit": ing.unit,
                "is_optional": ing.is_optional,
                "substitutes": get_substitutions_for(ing.ingredient_name, pantry_names),
            })
            if expiring_match:
                expiring_ingredients_used.append(expiring_match)
        else:
            subs = get_substitutions_for(ing.ingredient_name, pantry_names)
            if not ing.is_optional:
                # If a substitute is available in pantry, give partial credit
                if any(s["in_pantry"] for s in subs):
                    satisfied_score += 0.35
            missing_ingredients.append({
                "ingredient_name": ing.ingredient_name,
                "required_quantity": needed_qty,
                "missing_quantity": needed_qty,
                "unit": ing.unit,
                "is_optional": ing.is_optional,
                "substitutes": subs,
            })
            if subs:
                substitution_suggestions.append({
                    "missing_ingredient": ing.ingredient_name,
                    "options": subs,
                })

    availability_pct = round((satisfied_score / max(required_count, 1)) * 100, 1)
    required_missing_count = sum(1 for m in missing_ingredients if not m["is_optional"])
    is_fully_available = required_missing_count == 0
    uses_expiring = len(expiring_ingredients_used) > 0

    expiring_bonus = sum(max(10, e["priority_score"] * 0.3) for e in expiring_ingredients_used)
    missing_penalty = required_missing_count * 8
    recommendation_score = round(availability_pct + expiring_bonus - missing_penalty, 1)

    match_tier = (
        "ready"
        if is_fully_available
        else ("expiring_rescue" if uses_expiring else ("almost_ready" if availability_pct >= 60 else "missing_items"))
    )

    return {
        "id": recipe.id,
        "title": recipe.title,
        "slug": recipe.slug,
        "description": recipe.description,
        "cuisine": recipe.cuisine,
        "meal_type": recipe.meal_type,
        "difficulty": recipe.difficulty,
        "prep_time_minutes": recipe.prep_time_minutes,
        "cook_time_minutes": recipe.cook_time_minutes,
        "total_time_minutes": recipe.prep_time_minutes + recipe.cook_time_minutes,
        "speed_label": classify_prep_speed(recipe.prep_time_minutes + recipe.cook_time_minutes),
        "servings": servings_override or recipe.servings,
        "base_servings": recipe.servings,
        "dietary_tags": recipe.dietary_tags or [],
        "image_url": recipe.image_url,
        "is_starter": recipe.is_starter,
        "is_favourite": bool(favourite_ids and recipe.id in favourite_ids),
        "availability_percentage": availability_pct,
        "is_fully_available": is_fully_available,
        "uses_expiring_ingredients": uses_expiring,
        "match_tier": match_tier,
        "missing_count": required_missing_count,
        "recommendation_score": recommendation_score,
        "matched_ingredients": matched_ingredients,
        "missing_ingredients": missing_ingredients,
        "expiring_ingredients_used": expiring_ingredients_used,
        "substitution_suggestions": substitution_suggestions,
        "pantry_substitutes_count": sum(
            1 for s in substitution_suggestions if any(opt["in_pantry"] for opt in s["options"])
        ),
        "ingredients": [
            {
                "id": ing.id,
                "ingredient_name": ing.ingredient_name,
                "quantity": round(ing.quantity * scale, 2),
                "unit": ing.unit,
                "is_optional": ing.is_optional,
                "substitutes": ing.substitutes or [],
            }
            for ing in recipe.ingredients
        ],
        "instructions": [
            {
                "id": step.id,
                "step_number": step.step_number,
                "instruction_text": step.instruction_text,
                "duration_minutes": step.duration_minutes,
            }
            for step in recipe.instructions
        ],
    }


def cook_recipe_and_deduct(
    db: Session,
    household_id: int,
    recipe: Recipe,
    user: User,
    servings: int,
    deduct_inventory: bool = True,
) -> dict:
    scale = servings / max(recipe.servings, 1)
    deductions: list[dict] = []
    now = datetime.now(timezone.utc)

    if deduct_inventory:
        pantry_items = (
            db.query(Ingredient)
            .filter(
                Ingredient.household_id == household_id,
                Ingredient.status == "available",
                Ingredient.quantity > 0,
            )
            .order_by(Ingredient.expiry_date.asc().nullslast())
            .all()
        )
        pantry_by_norm: dict[str, list[Ingredient]] = {}
        for item in pantry_items:
            pantry_by_norm.setdefault(item.normalized_name, []).append(item)

        for req_ing in recipe.ingredients:
            needed_qty = round(req_ing.quantity * scale, 3)
            norm = req_ing.normalized_name or normalize_ingredient_name(req_ing.ingredient_name)
            candidates = pantry_by_norm.get(norm, [])
            remaining_needed_in_req_unit = needed_qty

            for p in candidates:
                if remaining_needed_in_req_unit <= 0 or p.quantity <= 0:
                    break
                deduct_in_pantry_unit = convert_quantity(
                    remaining_needed_in_req_unit,
                    req_ing.unit,
                    p.unit,
                    req_ing.ingredient_name,
                )
                if deduct_in_pantry_unit is None:
                    # Conservative fallback if units cannot be converted
                    deduct_in_pantry_unit = min(p.quantity, remaining_needed_in_req_unit)

                actual_deduct = round(min(p.quantity, deduct_in_pantry_unit), 3)
                if actual_deduct <= 0:
                    continue

                p.quantity = round(max(0.0, p.quantity - actual_deduct), 3)
                if p.quantity <= 0:
                    p.status = "consumed"
                p.updated_at = now

                used_in_req = convert_quantity(actual_deduct, p.unit, req_ing.unit, req_ing.ingredient_name)
                if used_in_req is None:
                    remaining_needed_in_req_unit = 0
                else:
                    remaining_needed_in_req_unit = max(0.0, remaining_needed_in_req_unit - used_in_req)

                est_val = estimate_item_value(actual_deduct, p.unit, p.category, p.estimated_unit_price)
                db.add(InventoryTransaction(
                    household_id=household_id,
                    ingredient_id=p.id,
                    ingredient_name=p.name,
                    category=p.category,
                    action="cooked_deduction",
                    quantity_delta=-actual_deduct,
                    unit=p.unit,
                    estimated_value=est_val,
                    reason=f"Cooked {recipe.title} ({servings} servings)",
                    performed_by=user.full_name,
                ))
                deductions.append({
                    "ingredient": p.name,
                    "deducted_quantity": actual_deduct,
                    "unit": p.unit,
                    "remaining_quantity": p.quantity,
                })

    db.add(ActivityLog(
        household_id=household_id,
        user_id=user.id,
        actor_name=user.full_name,
        event_type="recipe_cooked",
        entity_type="recipe",
        entity_id=recipe.id,
        summary=f"Cooked {recipe.title} for {servings} servings ({len(deductions)} pantry items updated)",
        metadata_json={"recipe_title": recipe.title, "servings": servings, "deductions": deductions},
    ))
    db.commit()
    return {
        "recipe_id": recipe.id,
        "recipe_title": recipe.title,
        "servings": servings,
        "deducted_items": deductions,
    }
