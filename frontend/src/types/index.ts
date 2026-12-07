export type PageKey =
  | 'dashboard'
  | 'inventory'
  | 'expiry'
  | 'recipes'
  | 'grocery'
  | 'planner'
  | 'analytics'
  | 'activity'
  | 'household'
  | 'settings';

export interface HouseholdSummary {
  id: number;
  name: string;
  role: 'owner' | 'member';
  default_currency: string;
}

export interface UserProfile {
  id: number;
  email: string;
  full_name: string;
  preferred_theme: 'light' | 'dark';
  currency: string;
  avatar_color: string;
  active_household: HouseholdSummary | null;
  active_role: 'owner' | 'member';
  households: HouseholdSummary[];
}

export interface ExpiryInfo {
  bucket: 'expired' | 'today' | 'within_3_days' | 'within_7_days' | 'within_30_days' | 'safe' | 'no_expiry';
  status_label: string;
  indicator_color: 'red' | 'orange' | 'yellow' | 'green';
  days_remaining: number | null;
  priority_score: number;
  is_urgent: boolean;
  is_expired: boolean;
}

export interface IngredientItem {
  id: number;
  household_id: number;
  name: string;
  normalized_name: string;
  category: string;
  quantity: number;
  unit: string;
  min_quantity: number;
  is_low_stock: boolean;
  purchase_date: string | null;
  expiry_date: string | null;
  brand: string;
  storage_location: string;
  image_url: string;
  notes: string;
  estimated_unit_price: number;
  estimated_total_value: number;
  status: 'available' | 'consumed' | 'discarded' | 'donated';
  expiry_info: ExpiryInfo;
  created_at: string;
  updated_at: string;
}

export interface RecipeMatch {
  id: number;
  title: string;
  slug: string;
  description: string;
  cuisine: string;
  meal_type: string;
  difficulty: string;
  prep_time_minutes: number;
  cook_time_minutes: number;
  total_time_minutes: number;
  speed_label?: string;
  servings: number;
  base_servings: number;
  dietary_tags: string[];
  image_url: string;
  is_starter: boolean;
  is_favourite: boolean;
  availability_percentage: number;
  is_fully_available: boolean;
  uses_expiring_ingredients: boolean;
  match_tier: string;
  missing_count: number;
  recommendation_score: number;
  pantry_substitutes_count?: number;
  matched_ingredients: {
    ingredient_name: string;
    required_quantity: number;
    unit: string;
    available_quantity: number;
    is_optional: boolean;
    status: string;
  }[];
  missing_ingredients: {
    ingredient_name: string;
    required_quantity: number;
    missing_quantity: number;
    unit: string;
    is_optional: boolean;
    substitutes: { substitute: string; note: string; in_pantry: boolean }[];
  }[];
  expiring_ingredients_used: {
    ingredient_id: number;
    name: string;
    expiry_date: string | null;
    days_remaining: number | null;
    indicator_color: string;
  }[];
  substitution_suggestions: {
    missing_ingredient: string;
    options: { substitute: string; note: string; in_pantry: boolean }[];
  }[];
  ingredients: {
    id: number;
    ingredient_name: string;
    quantity: number;
    unit: string;
    is_optional: boolean;
    substitutes: string[];
  }[];
  instructions: {
    id: number;
    step_number: number;
    instruction_text: string;
    duration_minutes: number;
  }[];
}

export interface GroceryItem {
  id: number;
  grocery_list_id: number;
  name: string;
  category: string;
  quantity: number;
  unit: string;
  estimated_price: number;
  purchased: boolean;
  purchased_at: string | null;
  purchase_count: number;
  source_type: string;
  source_ref: string;
  notes: string;
  created_at: string;
}

export interface MealPlanItem {
  id: number;
  plan_date: string;
  day_of_week: string;
  meal_slot: 'breakfast' | 'lunch' | 'snacks' | 'dinner';
  recipe_id: number | null;
  recipe_title: string;
  recipe_cuisine: string;
  total_time_minutes: number;
  custom_meal_name: string;
  servings: number;
  completed: boolean;
  completed_at: string | null;
  notes: string;
}

export interface NotificationItem {
  id: string;
  severity: 'critical' | 'warning' | 'info';
  title: string;
  description: string;
  target_page: PageKey;
  ingredient_id?: number;
}
