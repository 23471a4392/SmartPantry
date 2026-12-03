from datetime import date, datetime, timedelta, timezone
from sqlalchemy.orm import Session

from app.data.starter_recipes import STARTER_RECIPES
from app.models import (
    ActivityLog,
    CustomCategory,
    CustomUnit,
    FavouriteRecipe,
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
    RecipeInstruction,
    User,
)
from app.schemas import VALID_CATEGORIES
from app.security import hash_password
from app.services.intelligence import normalize_ingredient_name


DEFAULT_UNITS = [
    ("Pieces", "pcs", "count", 1.0),
    ("Grams", "g", "weight", 1.0),
    ("Kilograms", "kg", "weight", 1000.0),
    ("Milliliters", "ml", "volume", 1.0),
    ("Liters", "l", "volume", 1000.0),
    ("Tablespoons", "tbsp", "volume", 15.0),
    ("Teaspoons", "tsp", "volume", 5.0),
    ("Cups", "cup", "volume", 240.0),
    ("Cloves", "cloves", "count", 1.0),
    ("Slices", "slices", "count", 1.0),
    ("Bunches", "bunch", "count", 1.0),
    ("Packs", "packs", "count", 1.0),
]

CATEGORY_COLORS = {
    "Vegetables": "#2E6F4E",
    "Fruits": "#C66B4E",
    "Dairy": "#D4AC63",
    "Grains": "#8B6F47",
    "Pulses": "#A6633C",
    "Meat": "#9E4747",
    "Seafood": "#4A7C7E",
    "Spices": "#B35D2E",
    "Snacks": "#C29243",
    "Beverages": "#567D5B",
    "Frozen foods": "#5C736B",
    "Bakery": "#B8844A",
    "Other": "#6A6E65",
}


def seed_recipes(db: Session) -> None:
    existing_slugs = {r.slug for r in db.query(Recipe.slug).all()}
    for item in STARTER_RECIPES:
        if item["slug"] in existing_slugs:
            continue
        recipe = Recipe(
            title=item["title"],
            slug=item["slug"],
            description=item["description"],
            cuisine=item["cuisine"],
            meal_type=item["meal_type"],
            difficulty=item["difficulty"],
            prep_time_minutes=item["prep_time_minutes"],
            cook_time_minutes=item["cook_time_minutes"],
            servings=item["servings"],
            dietary_tags=item["dietary_tags"],
            is_starter=True,
        )
        db.add(recipe)
        db.flush()
        for ing in item["ingredients"]:
            db.add(RecipeIngredient(
                recipe_id=recipe.id,
                ingredient_name=ing["name"],
                normalized_name=normalize_ingredient_name(ing["name"]),
                quantity=ing["qty"],
                unit=ing["unit"],
                is_optional=ing.get("is_optional", False),
                substitutes=[],
            ))
        for step in item["instructions"]:
            db.add(RecipeInstruction(
                recipe_id=recipe.id,
                step_number=step["step"],
                instruction_text=step["text"],
                duration_minutes=step.get("duration", 0),
            ))
    db.commit()


def seed_household_defaults(db: Session, household_id: int) -> None:
    if db.query(CustomCategory).filter(CustomCategory.household_id == household_id).count() == 0:
        for cat in VALID_CATEGORIES:
            db.add(CustomCategory(
                household_id=household_id,
                name=cat,
                icon="Leaf" if cat in ("Vegetables", "Fruits", "Spices") else "Package",
                color=CATEGORY_COLORS.get(cat, "#183D32"),
                is_default=True,
            ))
    if db.query(CustomUnit).filter(CustomUnit.household_id == household_id).count() == 0:
        for name, abbr, utype, factor in DEFAULT_UNITS:
            db.add(CustomUnit(
                household_id=household_id,
                name=name,
                abbreviation=abbr,
                unit_type=utype,
                to_base_factor=factor,
                is_default=True,
            ))
    if db.query(GroceryList).filter(GroceryList.household_id == household_id).count() == 0:
        db.add(GroceryList(household_id=household_id, name="Weekly Household Groceries", is_active=True))
    db.commit()


def seed_demo_data_if_empty(db: Session) -> None:
    seed_recipes(db)
    if db.query(User).count() > 0:
        return

    today = date.today()
    now = datetime.now(timezone.utc)

    owner = User(
        email="maya@smartpantry.local",
        full_name="Maya Nair",
        password_hash=hash_password("SmartPantry123!"),
        preferred_theme="light",
        currency="USD",
        avatar_color="#183D32",
    )
    member = User(
        email="arjun@smartpantry.local",
        full_name="Arjun Rao",
        password_hash=hash_password("MemberPass123!"),
        preferred_theme="light",
        currency="USD",
        avatar_color="#C66B4E",
    )
    db.add_all([owner, member])
    db.flush()

    household = Household(
        name="Botanical Kitchen Household",
        description="Shared family pantry focused on zero-waste seasonal cooking.",
        dietary_preferences=["Vegetarian-Friendly", "Whole Foods"],
        default_currency="USD",
        low_stock_threshold=1.0,
        expiry_warning_days=3,
        created_by=owner.id,
    )
    db.add(household)
    db.flush()

    db.add_all([
        HouseholdMember(
            household_id=household.id,
            user_id=owner.id,
            display_name=owner.full_name,
            email=owner.email,
            role="owner",
        ),
        HouseholdMember(
            household_id=household.id,
            user_id=member.id,
            display_name=member.full_name,
            email=member.email,
            role="member",
        ),
    ])
    db.commit()
    seed_household_defaults(db, household.id)

    starter_inventory = [
        ("Roma Tomatoes", "Vegetables", 8, "pcs", 2, today - timedelta(days=4), today + timedelta(days=2), "GreenValley Farms", "Refrigerator", 0.45, "Ripening quickly - ideal for pasta or pulao"),
        ("Red Onions", "Vegetables", 5, "pcs", 2, today - timedelta(days=5), today + timedelta(days=14), "FarmFresh", "Pantry shelf", 0.40, "Dry cool basket"),
        ("Baby Spinach", "Vegetables", 250, "g", 100, today - timedelta(days=5), today, "Organic Greens", "Refrigerator", 0.012, "Expires today - use in scramble or palak paneer"),
        ("Potatoes", "Vegetables", 6, "pcs", 2, today - timedelta(days=6), today + timedelta(days=18), "Local Harvest", "Pantry shelf", 0.35, ""),
        ("Garlic", "Vegetables", 12, "cloves", 4, today - timedelta(days=7), today + timedelta(days=25), "", "Countertop", 0.10, "1 whole bulb"),
        ("Ginger", "Vegetables", 3, "pcs", 1, today - timedelta(days=4), today + timedelta(days=9), "", "Refrigerator", 0.40, ""),
        ("Basmati Rice", "Grains", 1.5, "kg", 0.5, today - timedelta(days=15), today + timedelta(days=180), "Royal Heritage", "Pantry shelf", 3.20, "Airtight glass jar"),
        ("Spaghetti Pasta", "Grains", 500, "g", 200, today - timedelta(days=10), today + timedelta(days=240), "De Cecco", "Kitchen cabinet", 0.006, ""),
        ("Whole Milk", "Dairy", 1.0, "l", 0.5, today - timedelta(days=5), today + timedelta(days=1), "MeadowGold", "Refrigerator", 2.20, "Check freshness before pouring"),
        ("Plain Yogurt", "Dairy", 400, "g", 150, today - timedelta(days=4), today + timedelta(days=4), "Artisan Dairy", "Refrigerator", 0.008, "Great for curd rice or lassi"),
        ("Unsalted Butter", "Dairy", 150, "g", 50, today - timedelta(days=12), today + timedelta(days=22), "Kerrygold", "Refrigerator", 0.02, ""),
        ("Paneer", "Dairy", 250, "g", 100, today - timedelta(days=3), today + timedelta(days=3), "Malai Fresh", "Refrigerator", 0.018, "Use within 3 days"),
        ("Yellow Lentils (Toor Dal)", "Pulses", 800, "g", 250, today - timedelta(days=20), today + timedelta(days=210), "24 Mantra", "Pantry shelf", 0.005, ""),
        ("Chickpeas", "Pulses", 400, "g", 150, today - timedelta(days=14), today + timedelta(days=190), "Organic", "Pantry shelf", 0.004, ""),
        ("Extra Virgin Olive Oil", "Other", 450, "ml", 100, today - timedelta(days=25), today + timedelta(days=180), "Terra Delyssa", "Kitchen cabinet", 0.018, ""),
        ("Cumin Seeds", "Spices", 80, "g", 20, today - timedelta(days=30), today + timedelta(days=300), "SpiceCraft", "Kitchen cabinet", 0.03, ""),
        ("Turmeric Powder", "Spices", 90, "g", 20, today - timedelta(days=30), today + timedelta(days=300), "SpiceCraft", "Kitchen cabinet", 0.025, ""),
        ("Garam Masala", "Spices", 60, "g", 15, today - timedelta(days=25), today + timedelta(days=240), "SpiceCraft", "Kitchen cabinet", 0.04, ""),
        ("Mustard Seeds", "Spices", 75, "g", 15, today - timedelta(days=28), today + timedelta(days=290), "SpiceCraft", "Kitchen cabinet", 0.02, ""),
        ("Lemons", "Fruits", 2, "pcs", 2, today - timedelta(days=4), today + timedelta(days=5), "Citrus Grove", "Refrigerator", 0.55, "Low stock threshold reached"),
        ("Ripe Bananas", "Fruits", 3, "pcs", 2, today - timedelta(days=3), today + timedelta(days=2), "Tropical", "Countertop", 0.30, "Spotty - use for oats or pancakes"),
        ("Pasture Eggs", "Dairy", 6, "pcs", 4, today - timedelta(days=6), today + timedelta(days=6), "HappyHen", "Refrigerator", 0.42, ""),
        ("Sourdough Bread", "Bakery", 2, "slices", 4, today - timedelta(days=5), today - timedelta(days=1), "Hearth Bakery", "Countertop", 0.50, "Past best-before date - inspect carefully"),
        ("Rolled Oats", "Grains", 120, "g", 150, today - timedelta(days=18), today + timedelta(days=120), "Quaker", "Pantry shelf", 0.005, "Low stock"),
        ("Fresh Coriander", "Vegetables", 1, "bunch", 1, today - timedelta(days=6), today - timedelta(days=2), "Local Market", "Refrigerator", 1.20, "Expired bunch needing disposal check"),
        ("Frozen Green Peas", "Frozen foods", 400, "g", 150, today - timedelta(days=20), today + timedelta(days=150), "HarvestFreeze", "Freezer", 0.006, ""),
        ("Green Tea", "Beverages", 25, "packs", 10, today - timedelta(days=15), today + timedelta(days=280), "PureLeaf", "Kitchen cabinet", 0.25, ""),
        ("Roasted Almonds", "Snacks", 180, "g", 50, today - timedelta(days=10), today + timedelta(days=90), "NutHouse", "Pantry shelf", 0.02, ""),
    ]

    created_ings: list[Ingredient] = []
    for name, cat, qty, unit, min_q, pdate, edate, brand, loc, price, notes in starter_inventory:
        ing = Ingredient(
            household_id=household.id,
            name=name,
            normalized_name=normalize_ingredient_name(name),
            category=cat,
            quantity=qty,
            unit=unit,
            min_quantity=min_q,
            purchase_date=pdate,
            expiry_date=edate,
            brand=brand,
            storage_location=loc,
            notes=notes,
            estimated_unit_price=price,
            status="available",
        )
        db.add(ing)
        db.flush()
        created_ings.append(ing)
        db.add(InventoryTransaction(
            household_id=household.id,
            ingredient_id=ing.id,
            ingredient_name=ing.name,
            category=ing.category,
            action="added",
            quantity_delta=qty,
            unit=unit,
            estimated_value=round(qty * price, 2),
            reason="Initial household pantry setup",
            performed_by=owner.full_name,
            created_at=now - timedelta(days=3),
        ))

    # Historical consumption and waste events over last 21 days so Analytics charts are meaningful
    historical_consumption = [
        ("Roma Tomatoes", "Vegetables", 4, "pcs", 1.80, 12),
        ("Basmati Rice", "Grains", 0.5, "kg", 1.60, 10),
        ("Whole Milk", "Dairy", 1.0, "l", 2.20, 8),
        ("Pasture Eggs", "Dairy", 6, "pcs", 2.52, 6),
        ("Baby Spinach", "Vegetables", 150, "g", 1.80, 5),
        ("Yellow Lentils (Toor Dal)", "Pulses", 250, "g", 1.25, 3),
        ("Plain Yogurt", "Dairy", 200, "g", 1.60, 2),
        ("Paneer", "Dairy", 200, "g", 3.60, 1),
    ]
    for name, cat, qty, unit, val, days_ago in historical_consumption:
        db.add(InventoryTransaction(
            household_id=household.id,
            ingredient_name=name,
            category=cat,
            action="consumed",
            quantity_delta=-qty,
            unit=unit,
            estimated_value=val,
            reason="Cooked home meal",
            performed_by=owner.full_name if days_ago % 2 == 0 else member.full_name,
            created_at=now - timedelta(days=days_ago),
        ))

    historical_waste = [
        ("Fresh Coriander", "Vegetables", 1, "bunch", "expired_waste", "Wilted before use", 1.20, 11),
        ("Greek Yogurt", "Dairy", 150, "g", "discarded", "Left open too long", 1.45, 7),
        ("Berries", "Fruits", 120, "g", "expired_waste", "Mold spots", 2.40, 4),
    ]
    for name, cat, qty, unit, dtype, reason, cost, days_ago in historical_waste:
        db.add(FoodWasteRecord(
            household_id=household.id,
            ingredient_name=name,
            category=cat,
            quantity=qty,
            unit=unit,
            disposal_type=dtype,
            reason=reason,
            estimated_cost=cost,
            recorded_at=now - timedelta(days=days_ago),
        ))

    glist = db.query(GroceryList).filter(GroceryList.household_id == household.id).first()
    if glist:
        db.add_all([
            GroceryItem(
                grocery_list_id=glist.id,
                household_id=household.id,
                name="Rolled Oats",
                normalized_name="oat",
                category="Grains",
                quantity=500,
                unit="g",
                estimated_price=3.40,
                purchased=False,
                purchase_count=3,
                source_type="low_stock",
                source_ref="Low stock alert",
            ),
            GroceryItem(
                grocery_list_id=glist.id,
                household_id=household.id,
                name="Lemons",
                normalized_name="lemon",
                category="Fruits",
                quantity=4,
                unit="pcs",
                estimated_price=2.20,
                purchased=False,
                purchase_count=4,
                source_type="manual",
            ),
            GroceryItem(
                grocery_list_id=glist.id,
                household_id=household.id,
                name="Capsicum",
                normalized_name="capsicum",
                category="Vegetables",
                quantity=2,
                unit="pcs",
                estimated_price=1.90,
                purchased=False,
                purchase_count=2,
                source_type="recipe",
                source_ref="Vegetable Fried Rice",
            ),
            GroceryItem(
                grocery_list_id=glist.id,
                household_id=household.id,
                name="Basmati Rice",
                normalized_name="rice",
                category="Grains",
                quantity=1,
                unit="kg",
                estimated_price=4.50,
                purchased=True,
                purchased_at=now - timedelta(days=3),
                purchase_count=5,
                source_type="manual",
            ),
        ])

    # Seed sample weekly meal plans and favourite recipes
    recipes = db.query(Recipe).all()
    recipe_by_slug = {r.slug: r for r in recipes}
    monday = today - timedelta(days=today.weekday())
    sample_plans = [
        (monday, "breakfast", "spinach-herb-scrambled-eggs", 2, True),
        (monday, "lunch", "classic-tomato-onion-rice-pulao", 3, True),
        (monday, "dinner", "tomato-basil-pantry-pasta", 2, False),
        (monday + timedelta(days=1), "lunch", "south-indian-curd-rice", 2, False),
        (monday + timedelta(days=1), "dinner", "dal-tadka", 3, False),
        (monday + timedelta(days=2), "dinner", "palak-paneer", 3, False),
    ]
    for pdate, slot, slug, servings, done in sample_plans:
        r = recipe_by_slug.get(slug)
        if r:
            db.add(MealPlan(
                household_id=household.id,
                plan_date=pdate,
                day_of_week=pdate.strftime("%A"),
                meal_slot=slot,
                recipe_id=r.id,
                servings=servings,
                completed=done,
                completed_at=now if done else None,
            ))

    for fav_slug in ("tomato-basil-pantry-pasta", "palak-paneer", "south-indian-curd-rice"):
        r = recipe_by_slug.get(fav_slug)
        if r:
            db.add(FavouriteRecipe(household_id=household.id, user_id=owner.id, recipe_id=r.id))

    db.add_all([
        ActivityLog(
            household_id=household.id,
            user_id=owner.id,
            actor_name=owner.full_name,
            event_type="household_created",
            entity_type="household",
            entity_id=household.id,
            summary="Created Botanical Kitchen Household workspace",
            created_at=now - timedelta(days=5),
        ),
        ActivityLog(
            household_id=household.id,
            user_id=owner.id,
            actor_name=owner.full_name,
            event_type="ingredient_added",
            entity_type="ingredient",
            summary="Stocked 28 starter pantry ingredients across 5 storage zones",
            created_at=now - timedelta(days=3),
        ),
        ActivityLog(
            household_id=household.id,
            user_id=member.id,
            actor_name=member.full_name,
            event_type="recipe_cooked",
            entity_type="recipe",
            summary="Cooked Classic Tomato Onion Rice Pulao for 3 servings",
            created_at=now - timedelta(days=1),
        ),
    ])
    db.commit()
