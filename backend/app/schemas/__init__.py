from datetime import date, datetime
from pydantic import BaseModel, Field, field_validator, model_validator


VALID_CATEGORIES = [
    "Vegetables",
    "Fruits",
    "Dairy",
    "Grains",
    "Pulses",
    "Meat",
    "Seafood",
    "Spices",
    "Snacks",
    "Beverages",
    "Frozen foods",
    "Bakery",
    "Other",
]

VALID_STORAGE_LOCATIONS = [
    "Refrigerator",
    "Freezer",
    "Pantry shelf",
    "Kitchen cabinet",
    "Countertop",
]


class RegisterRequest(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=6, max_length=128)
    household_name: str | None = Field(default=None, max_length=120)

    @field_validator("email")
    @classmethod
    def clean_email(cls, v: str) -> str:
        cleaned = v.strip().lower()
        if "@" not in cleaned or "." not in cleaned.split("@")[-1]:
            raise ValueError("Please enter a valid email address.")
        return cleaned

    @field_validator("full_name")
    @classmethod
    def clean_full_name(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 2:
            raise ValueError("Full name must contain at least 2 non-space characters.")
        return cleaned

    @field_validator("password")
    @classmethod
    def check_password_non_blank(cls, v: str) -> str:
        if len(v.strip()) < 6:
            raise ValueError("Password must contain at least 6 non-whitespace characters.")
        return v


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_login_email(cls, v: str) -> str:
        return v.strip().lower()


class UserProfileUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    preferred_theme: str | None = Field(default=None, pattern="^(light|dark)$")
    currency: str | None = Field(default=None, min_length=1, max_length=10)
    avatar_color: str | None = Field(default=None, pattern=r"^#[0-9A-Fa-f]{6}$")


class PasswordChangeRequest(BaseModel):
    current_password: str = Field(min_length=1)
    new_password: str = Field(min_length=6, max_length=128)

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, v: str) -> str:
        if len(v.strip()) < 6:
            raise ValueError("New password must contain at least 6 non-whitespace characters.")
        return v


class IngredientCreate(BaseModel):
    name: str = Field(min_length=1, max_length=140)
    category: str = Field(min_length=1, max_length=60)
    quantity: float = Field(gt=0)
    unit: str = Field(min_length=1, max_length=30)
    min_quantity: float = Field(default=1.0, ge=0)
    purchase_date: date | None = None
    expiry_date: date | None = None
    brand: str = Field(default="", max_length=100)
    storage_location: str = Field(default="Pantry shelf", max_length=60)
    image_url: str = Field(default="", max_length=500)
    notes: str = Field(default="", max_length=1000)
    estimated_unit_price: float = Field(default=0.0, ge=0)
    merge_duplicate: bool = False

    @field_validator("name", "unit")
    @classmethod
    def strip_required_text(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank.")
        return cleaned

    @model_validator(mode="after")
    def validate_date_order(self):
        if self.purchase_date and self.expiry_date and self.expiry_date < self.purchase_date:
            raise ValueError("Expiry date cannot be earlier than purchase date.")
        return self


class IngredientUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=140)
    category: str | None = Field(default=None, min_length=1, max_length=60)
    quantity: float | None = Field(default=None, ge=0)
    unit: str | None = Field(default=None, min_length=1, max_length=30)
    min_quantity: float | None = Field(default=None, ge=0)
    purchase_date: date | None = None
    expiry_date: date | None = None
    brand: str | None = Field(default=None, max_length=100)
    storage_location: str | None = Field(default=None, max_length=60)
    image_url: str | None = Field(default=None, max_length=500)
    notes: str | None = Field(default=None, max_length=1000)
    estimated_unit_price: float | None = Field(default=None, ge=0)
    status: str | None = Field(default=None, pattern="^(available|consumed|discarded|donated)$")


class ExpiryActionRequest(BaseModel):
    action: str = Field(pattern="^(consumed|discarded|donated|available)$")
    quantity: float | None = Field(default=None, gt=0)
    reason: str = Field(default="", max_length=200)


class RecipeIngredientIn(BaseModel):
    ingredient_name: str = Field(min_length=1, max_length=140)
    quantity: float = Field(gt=0)
    unit: str = Field(min_length=1, max_length=30)
    is_optional: bool = False
    substitutes: list[str] = Field(default_factory=list)


class RecipeInstructionIn(BaseModel):
    step_number: int = Field(ge=1)
    instruction_text: str = Field(min_length=2, max_length=1000)
    duration_minutes: int = Field(default=0, ge=0)


class RecipeCreate(BaseModel):
    title: str = Field(min_length=2, max_length=160)
    description: str = Field(default="", max_length=1000)
    cuisine: str = Field(min_length=2, max_length=60)
    meal_type: str = Field(min_length=2, max_length=40)
    difficulty: str = Field(default="Medium", pattern="^(Easy|Medium|Hard)$")
    prep_time_minutes: int = Field(default=15, ge=0, le=600)
    cook_time_minutes: int = Field(default=20, ge=0, le=600)
    servings: int = Field(default=2, ge=1, le=50)
    dietary_tags: list[str] = Field(default_factory=list)
    ingredients: list[RecipeIngredientIn] = Field(min_length=1)
    instructions: list[RecipeInstructionIn] = Field(min_length=1)

    @field_validator("title", "cuisine", "meal_type")
    @classmethod
    def trim_non_blank_recipe_fields(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 2:
            raise ValueError("Recipe metadata fields cannot be blank.")
        return cleaned


class RecipeUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=160)
    description: str | None = Field(default=None, max_length=1000)
    cuisine: str | None = Field(default=None, min_length=2, max_length=60)
    meal_type: str | None = Field(default=None, min_length=2, max_length=40)
    difficulty: str | None = Field(default=None, pattern="^(Easy|Medium|Hard)$")
    prep_time_minutes: int | None = Field(default=None, ge=0, le=600)
    cook_time_minutes: int | None = Field(default=None, ge=0, le=600)
    servings: int | None = Field(default=None, ge=1, le=50)


class CookRecipeRequest(BaseModel):
    servings: int = Field(default=2, ge=1, le=50)
    deduct_inventory: bool = True


class AddMissingToGroceryRequest(BaseModel):
    servings: int | None = Field(default=None, ge=1, le=50)
    grocery_list_id: int | None = None


class GroceryListCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class GroceryItemCreate(BaseModel):
    grocery_list_id: int | None = None
    name: str = Field(min_length=1, max_length=140)
    category: str = Field(default="Other", max_length=60)
    quantity: float = Field(default=1.0, gt=0, le=10000)
    unit: str = Field(default="pcs", min_length=1, max_length=30)
    estimated_price: float = Field(default=0.0, ge=0, le=100000)

    @field_validator("name", "unit")
    @classmethod
    def clean_grocery_text(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Grocery item name and unit cannot be blank.")
        return cleaned
    source_type: str = Field(default="manual", max_length=30)
    source_ref: str = Field(default="", max_length=120)
    notes: str = Field(default="", max_length=400)


class GroceryItemUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=140)
    category: str | None = Field(default=None, max_length=60)
    quantity: float | None = Field(default=None, gt=0)
    unit: str | None = Field(default=None, min_length=1, max_length=30)
    estimated_price: float | None = Field(default=None, ge=0)
    purchased: bool | None = None
    notes: str | None = Field(default=None, max_length=400)
    add_to_pantry: bool = False
    expiry_date: date | None = None
    storage_location: str = "Pantry shelf"


class MealPlanCreate(BaseModel):
    plan_date: date
    meal_slot: str = Field(pattern="^(breakfast|lunch|snacks|dinner)$")
    recipe_id: int | None = None
    custom_meal_name: str = Field(default="", max_length=140)
    servings: int = Field(default=2, ge=1, le=30)
    notes: str = Field(default="", max_length=400)

    @model_validator(mode="after")
    def require_recipe_or_custom_name(self):
        if self.recipe_id is None and not self.custom_meal_name.strip():
            raise ValueError("Either recipe_id or custom_meal_name is required.")
        self.custom_meal_name = self.custom_meal_name.strip()
        return self


class MealPlanUpdate(BaseModel):
    plan_date: date | None = None
    meal_slot: str | None = Field(default=None, pattern="^(breakfast|lunch|snacks|dinner)$")
    recipe_id: int | None = None
    custom_meal_name: str | None = Field(default=None, max_length=140)
    servings: int | None = Field(default=None, ge=1, le=30)
    completed: bool | None = None
    deduct_inventory: bool = False
    notes: str | None = Field(default=None, max_length=400)


class DuplicateWeekRequest(BaseModel):
    source_week_start: date
    target_week_start: date


class HouseholdCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    description: str = Field(default="", max_length=400)
    dietary_preferences: list[str] = Field(default_factory=list)
    default_currency: str = Field(default="USD", max_length=10)


class HouseholdUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=400)
    dietary_preferences: list[str] | None = None
    default_currency: str | None = Field(default=None, min_length=3, max_length=10)
    low_stock_threshold: float | None = Field(default=None, ge=0.0, le=1000.0)
    expiry_warning_days: int | None = Field(default=None, ge=1, le=60)

    @field_validator("name")
    @classmethod
    def check_hh_name(cls, v: str | None) -> str | None:
        if v is not None:
            cleaned = v.strip()
            if len(cleaned) < 2:
                raise ValueError("Household name must have at least 2 characters.")
            return cleaned
        return v


class MemberInviteRequest(BaseModel):
    display_name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=255)
    role: str = Field(default="member", pattern="^(owner|member)$")

    @field_validator("email")
    @classmethod
    def clean_invite_email(cls, v: str) -> str:
        cleaned = v.strip().lower()
        if "@" not in cleaned or "." not in cleaned.split("@")[-1]:
            raise ValueError("Please enter a valid member email address.")
        return cleaned


class MemberRoleUpdate(BaseModel):
    role: str = Field(pattern="^(owner|member)$")


class CustomCategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    icon: str = Field(default="Package", max_length=40)
    color: str = Field(default="#183D32", pattern=r"^#[0-9A-Fa-f]{6}$")


class CustomUnitCreate(BaseModel):
    name: str = Field(min_length=1, max_length=40)
    abbreviation: str = Field(min_length=1, max_length=20)
    unit_type: str = Field(default="count", pattern="^(weight|volume|count)$")
    to_base_factor: float = Field(default=1.0, gt=0)


class MessageResponse(BaseModel):
    message: str
    timestamp: datetime | None = None
