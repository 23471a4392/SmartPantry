import re
from sqlalchemy.orm import Session

from app.models import GroceryItem, Ingredient


MODIFIER_WORDS = {
    "fresh",
    "organic",
    "ripe",
    "raw",
    "chopped",
    "diced",
    "sliced",
    "minced",
    "crushed",
    "grated",
    "ground",
    "whole",
    "large",
    "medium",
    "small",
    "baby",
    "dried",
    "frozen",
    "unsalted",
    "salted",
    "extra",
    "virgin",
    "pure",
}

SYNONYMS: dict[str, str] = {
    "roma tomato": "tomato",
    "cherry tomato": "tomato",
    "vine tomato": "tomato",
    "red onion": "onion",
    "yellow onion": "onion",
    "white onion": "onion",
    "basmati rice": "rice",
    "jasmine rice": "rice",
    "white rice": "rice",
    "brown rice": "rice",
    "sona masoori rice": "rice",
    "greek yogurt": "yogurt",
    "plain yogurt": "yogurt",
    "curd": "yogurt",
    "dahi": "yogurt",
    "cilantro": "coriander",
    "coriander leaves": "coriander",
    "bell pepper": "capsicum",
    "green bell pepper": "capsicum",
    "red bell pepper": "capsicum",
    "garbanzo bean": "chickpea",
    "garbanzo": "chickpea",
    "chana": "chickpea",
    "scallion": "spring onion",
    "green onion": "spring onion",
    "whole milk": "milk",
    "skim milk": "milk",
    "olive oil": "cooking oil",
    "vegetable oil": "cooking oil",
    "sunflower oil": "cooking oil",
    "cottage cheese": "paneer",
    "toor dal": "lentil",
    "moong dal": "lentil",
    "masoor dal": "lentil",
    "red lentil": "lentil",
    "yellow lentil": "lentil",
    "urad dal": "urad dal",
    "garlic clove": "garlic",
    "clove garlic": "garlic",
    "ginger root": "ginger",
    "green chili": "green chilli",
    "jalapeno": "green chilli",
    "egg": "egg",
    "eggs": "egg",
    "chicken breast": "chicken",
    "chicken thigh": "chicken",
    "spaghetti": "pasta",
    "penne": "pasta",
    "fusilli": "pasta",
    "all purpose flour": "flour",
    "wheat flour": "flour",
    "maida": "flour",
    "atta": "whole wheat flour",
    "aubergine": "eggplant",
    "brinjal": "eggplant",
    "courgette": "zucchini",
    "coriander powder": "coriander",
    "dhania": "coriander",
    "chilli flake": "chilli flakes",
    "chili flake": "chilli flakes",
    "methi": "fenugreek leaves",
}

SUBSTITUTION_MAP: dict[str, list[dict[str, str]]] = {
    "butter": [
        {"substitute": "ghee", "note": "1:1 ratio for sautéing or Indian dishes"},
        {"substitute": "olive oil", "note": "Use 3/4 quantity for cooking"},
        {"substitute": "coconut oil", "note": "1:1 dairy-free swap for baking"},
    ],
    "yogurt": [
        {"substitute": "buttermilk", "note": "Use slightly less for marinades"},
        {"substitute": "sour cream", "note": "1:1 creamy replacement"},
        {"substitute": "lemon juice + milk", "note": "1 tbsp lemon per cup milk, rest 5 min"},
    ],
    "milk": [
        {"substitute": "oat milk", "note": "1:1 plant-based swap"},
        {"substitute": "soy milk", "note": "1:1 high-protein swap"},
        {"substitute": "almond milk", "note": "1:1 light swap"},
    ],
    "paneer": [
        {"substitute": "tofu", "note": "Press firm tofu 15 min for similar texture"},
        {"substitute": "halloumi", "note": "Reduce added salt slightly"},
    ],
    "cream": [
        {"substitute": "yogurt", "note": "Stir in off-heat to prevent curdling"},
        {"substitute": "coconut milk", "note": "Rich dairy-free curry thickener"},
        {"substitute": "cashew paste", "note": "Blend soaked cashews with water"},
    ],
    "lemon": [
        {"substitute": "lime", "note": "1:1 citrus acidity"},
        {"substitute": "vinegar", "note": "Use 1/2 quantity"},
    ],
    "rice": [
        {"substitute": "quinoa", "note": "1:1 cooked grain base"},
        {"substitute": "millet", "note": "Great gluten-free traditional swap"},
    ],
    "tomato": [
        {"substitute": "tomato puree", "note": "2 tbsp puree per medium tomato"},
        {"substitute": "tamarind", "note": "Small pinch for tang in South Indian curries"},
    ],
    "coriander": [
        {"substitute": "parsley", "note": "1:1 fresh herb garnish"},
        {"substitute": "mint", "note": "Use half quantity for bright aroma"},
    ],
    "spinach": [
        {"substitute": "kale", "note": "Cook 2-3 minutes longer"},
        {"substitute": "fenugreek leaves", "note": "Great in Indian curries and flatbreads"},
    ],
    "garlic": [
        {"substitute": "garlic powder", "note": "1/4 tsp per clove"},
        {"substitute": "asafoetida", "note": "Tiny pinch for aromatic tempering"},
    ],
    "honey": [
        {"substitute": "maple syrup", "note": "1:1 vegan sweetener"},
        {"substitute": "jaggery", "note": "Grate or dissolve in warm water"},
    ],
    "soy sauce": [
        {"substitute": "tamari", "note": "1:1 gluten-free savory swap"},
        {"substitute": "coconut aminos", "note": "Slightly sweeter umami alternative"},
    ],
    "sugar": [
        {"substitute": "honey", "note": "Use 3/4 quantity and reduce liquid slightly"},
        {"substitute": "maple syrup", "note": "Great natural liquid sweetener"},
    ],
    "rice vinegar": [
        {"substitute": "apple cider vinegar", "note": "1:1 bright tang"},
        {"substitute": "lemon juice", "note": "Fresh citrus acidity swap"},
    ],
}

# Unit conversion table into canonical base units:
# weight -> grams (g), volume -> milliliters (ml), count -> pieces (pcs)
UNIT_ALIASES: dict[str, tuple[str, float]] = {
    "g": ("weight", 1.0),
    "gram": ("weight", 1.0),
    "grams": ("weight", 1.0),
    "kg": ("weight", 1000.0),
    "kilogram": ("weight", 1000.0),
    "kilograms": ("weight", 1000.0),
    "oz": ("weight", 28.3495),
    "ounce": ("weight", 28.3495),
    "lb": ("weight", 453.592),
    "lbs": ("weight", 453.592),
    "ml": ("volume", 1.0),
    "milliliter": ("volume", 1.0),
    "l": ("volume", 1000.0),
    "liter": ("volume", 1000.0),
    "liters": ("volume", 1000.0),
    "litre": ("volume", 1000.0),
    "pinch": ("volume", 0.5),
    "dash": ("volume", 0.6),
    "tsp": ("volume", 5.0),
    "tbsp": ("volume", 15.0),
    "fl oz": ("volume", 29.5735),
    "pint": ("volume", 473.176),
    "pints": ("volume", 473.176),
    "quart": ("volume", 946.353),
    "quarts": ("volume", 946.353),
    "cup": ("volume", 240.0),
    "cups": ("volume", 240.0),
    "pcs": ("count", 1.0),
    "pc": ("count", 1.0),
    "piece": ("count", 1.0),
    "pieces": ("count", 1.0),
    "clove": ("count", 1.0),
    "cloves": ("count", 1.0),
    "slice": ("count", 1.0),
    "slices": ("count", 1.0),
    "bunch": ("count", 1.0),
    "bunches": ("count", 1.0),
    "dozen": ("count", 12.0),
    "pack": ("count", 1.0),
    "packs": ("count", 1.0),
    "can": ("count", 1.0),
    "cans": ("count", 1.0),
    "bottle": ("count", 1.0),
    "bottles": ("count", 1.0),
}

# Fallback estimated cost per base unit or item when user did not enter unit price.
# Clearly labeled in Analytics UI as estimated reference assumptions.
CATEGORY_FALLBACK_UNIT_COST: dict[str, float] = {
    "Vegetables": 1.80,
    "Fruits": 2.20,
    "Dairy": 3.10,
    "Grains": 2.00,
    "Pulses": 2.40,
    "Meat": 6.50,
    "Seafood": 7.80,
    "Spices": 1.50,
    "Snacks": 2.60,
    "Beverages": 2.50,
    "Frozen foods": 3.80,
    "Bakery": 2.75,
    "Other": 2.00,
}

# Rough weight/volume <-> count heuristics for practical cooking math
COUNT_TO_GRAMS_APPROX: dict[str, float] = {
    "tomato": 120.0,
    "onion": 130.0,
    "potato": 150.0,
    "carrot": 80.0,
    "capsicum": 140.0,
    "lemon": 65.0,
    "egg": 55.0,
    "banana": 115.0,
    "apple": 170.0,
    "garlic": 5.0,
    "green chilli": 8.0,
    "bread": 30.0,
}


def _singularize(word: str) -> str:
    if len(word) <= 3:
        return word
    if word.endswith("ies") and len(word) > 4:
        return word[:-3] + "y"
    if word.endswith("oes") and len(word) > 4:
        return word[:-2]
    if word.endswith("ses") or word.endswith("ches") or word.endswith("shes"):
        return word[:-2]
    if word.endswith("s") and not word.endswith("ss") and not word.endswith("us"):
        return word[:-1]
    return word


def normalize_ingredient_name(name: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9\s]", " ", name.lower()).strip()
    tokens = [t for t in cleaned.split() if t and t not in MODIFIER_WORDS]
    if not tokens:
        tokens = cleaned.split()
    singular_tokens = [_singularize(t) for t in tokens]
    joined = " ".join(singular_tokens)
    if joined in SYNONYMS:
        return SYNONYMS[joined]
    # Check 2-word tail synonym
    if len(singular_tokens) >= 2:
        tail = " ".join(singular_tokens[-2:])
        if tail in SYNONYMS:
            return SYNONYMS[tail]
    return joined


def get_unit_info(unit: str) -> tuple[str, float] | None:
    return UNIT_ALIASES.get(unit.strip().lower())


def convert_quantity(
    qty: float,
    from_unit: str,
    to_unit: str,
    ingredient_name: str = "",
) -> float | None:
    fu = from_unit.strip().lower()
    tu = to_unit.strip().lower()
    if fu == tu:
        return qty

    from_info = get_unit_info(fu)
    to_info = get_unit_info(tu)
    if not from_info or not to_info:
        return None

    from_type, from_factor = from_info
    to_type, to_factor = to_info

    if from_type == to_type:
        return (qty * from_factor) / to_factor

    # Practical cross-domain conversion for water-like density or common produce counts
    norm = normalize_ingredient_name(ingredient_name) if ingredient_name else ""
    if {from_type, to_type} == {"weight", "volume"}:
        # Approximate 1 ml ~= 1 g for pantry matching
        base = qty * from_factor
        return base / to_factor

    if norm in COUNT_TO_GRAMS_APPROX:
        grams_per_pc = COUNT_TO_GRAMS_APPROX[norm]
        if from_type == "count" and to_type == "weight":
            return (qty * from_factor * grams_per_pc) / to_factor
        if from_type == "weight" and to_type == "count":
            return ((qty * from_factor) / grams_per_pc) / to_factor
        if from_type == "count" and to_type == "volume":
            return (qty * from_factor * grams_per_pc) / to_factor
        if from_type == "volume" and to_type == "count":
            return ((qty * from_factor) / grams_per_pc) / to_factor

    return None


def estimate_item_value(quantity: float, unit: str, category: str, unit_price: float) -> float:
    if unit_price > 0:
        return round(quantity * unit_price, 2)
    fallback = CATEGORY_FALLBACK_UNIT_COST.get(category, 2.0)
    uinfo = get_unit_info(unit)
    if uinfo:
        utype, factor = uinfo
        if utype == "weight":
            # Fallback cost represents roughly per 500g pack
            return round(max(0.25, ((quantity * factor) / 500.0) * fallback), 2)
        if utype == "volume":
            # Fallback cost represents roughly per 500ml pack
            return round(max(0.25, ((quantity * factor) / 500.0) * fallback), 2)
        return round(max(0.25, quantity * factor * (fallback * 0.45)), 2)
    return round(max(0.25, quantity * fallback), 2)


def get_substitutions_for(ingredient_name: str, pantry_names: set[str] | None = None) -> list[dict]:
    norm = normalize_ingredient_name(ingredient_name)
    candidates = SUBSTITUTION_MAP.get(norm, [])
    results = []
    for item in candidates:
        sub_norm = normalize_ingredient_name(item["substitute"])
        results.append({
            "substitute": item["substitute"],
            "note": item["note"],
            "in_pantry": bool(pantry_names and sub_norm in pantry_names),
        })
    return results


def find_duplicate_ingredient(
    db: Session,
    household_id: int,
    name: str,
    unit: str,
    exclude_id: int | None = None,
) -> Ingredient | None:
    norm = normalize_ingredient_name(name)
    query = db.query(Ingredient).filter(
        Ingredient.household_id == household_id,
        Ingredient.status == "available",
        Ingredient.normalized_name == norm,
    )
    if exclude_id is not None:
        query = query.filter(Ingredient.id != exclude_id)
    matches = query.all()
    if not matches:
        return None
    for m in matches:
        if m.unit.strip().lower() == unit.strip().lower():
            return m
    return matches[0]


def compute_smart_grocery_suggestions(db: Session, household_id: int, active_list_id: int | None) -> list[dict]:
    suggestions: list[dict] = []
    seen_norms: set[str] = set()

    if active_list_id:
        in_list = db.query(GroceryItem).filter(
            GroceryItem.grocery_list_id == active_list_id,
            GroceryItem.purchased == False,  # noqa: E712
        ).all()
        seen_norms.update(item.normalized_name for item in in_list)

    # 1. Low-stock items currently in inventory
    low_stock_items = db.query(Ingredient).filter(
        Ingredient.household_id == household_id,
        Ingredient.status == "available",
        Ingredient.quantity <= Ingredient.min_quantity,
    ).all()
    for item in low_stock_items:
        if item.normalized_name in seen_norms:
            continue
        seen_norms.add(item.normalized_name)
        restock_qty = max(1.0, round(max(item.min_quantity * 2 - item.quantity, 1.0), 2))
        suggestions.append({
            "name": item.name,
            "category": item.category,
            "suggested_quantity": restock_qty,
            "unit": item.unit,
            "reason": f"Low stock ({item.quantity:g} {item.unit} left, threshold {item.min_quantity:g})",
            "reason_type": "low_stock",
            "estimated_price": estimate_item_value(restock_qty, item.unit, item.category, item.estimated_unit_price),
        })

    # 2. Frequently purchased items missing from available pantry
    pantry_available = db.query(Ingredient).filter(
        Ingredient.household_id == household_id,
        Ingredient.status == "available",
        Ingredient.quantity > 0,
    ).all()
    pantry_norms = {i.normalized_name for i in pantry_available}

    freq_items = (
        db.query(GroceryItem)
        .filter(
            GroceryItem.household_id == household_id,
            GroceryItem.purchase_count >= 1,
        )
        .order_by(GroceryItem.purchase_count.desc())
        .limit(15)
        .all()
    )
    for item in freq_items:
        if item.normalized_name in seen_norms or item.normalized_name in pantry_norms:
            continue
        seen_norms.add(item.normalized_name)
        suggestions.append({
            "name": item.name,
            "category": item.category,
            "suggested_quantity": item.quantity,
            "unit": item.unit,
            "reason": f"Frequently purchased ({item.purchase_count}x) and out of stock",
            "reason_type": "frequent_staple",
            "estimated_price": item.estimated_price or estimate_item_value(item.quantity, item.unit, item.category, 0.0),
        })

    return suggestions[:10]



def calculate_total_pantry_value(items: list[Ingredient]) -> float:
    total = 0.0
    for item in items:
        if item.status == "available" and item.quantity > 0:
            total += estimate_item_value(item.quantity, item.unit, item.category, item.estimated_unit_price)
    return round(total, 2)



def matches_ingredient_query(name: str, query: str) -> bool:
    q = query.strip().lower()
    if not q:
        return True
    if q in name.lower():
        return True
    norm_name = normalize_ingredient_name(name)
    norm_q = normalize_ingredient_name(q)
    return bool(norm_q and norm_q in norm_name)
