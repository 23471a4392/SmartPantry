# SmartPantry Database Schema

Database engine: **SQLite** (via SQLAlchemy 2.0 ORM). Seeded automatically on cold start with **32 multi-cuisine starter recipes**, 2 demo household accounts, sample inventory across all 5 storage locations, grocery items, meal plans, and activity logs.

## Entity Relationship Overview

- **Users & Auth**: `users`, `sessions`
- **Households & Config**: `households`, `household_members`, `custom_categories`, `custom_units`
- **Pantry & Expiry**: `ingredients`, `inventory_transactions`, `food_waste_records`
- **Recipes**: `recipes`, `recipe_ingredients`, `recipe_instructions`, `favourite_recipes`
- **Groceries & Meal Planning**: `grocery_lists`, `grocery_items`, `meal_plans`
- **Audit**: `activity_logs`

## Table Definitions

| Table | Purpose | Key Columns & Relationships |
|---|---|---|
| `users` | Local user accounts | `id`, `email` (unique, indexed), `full_name`, `password_hash`, `preferred_theme`, `currency`, `avatar_color` (`#RRGGBB`), `created_at` |
| `sessions` | Active auth sessions | `id`, `user_id` -> `users.id` (cascade), `token_hash` (unique, indexed), `expires_at`, `created_at` |
| `households` | Household workspace & settings | `id`, `name`, `description`, `dietary_preferences` (JSON), `default_currency`, `low_stock_threshold`, `expiry_warning_days`, `created_by` -> `users.id` |
| `household_members` | Membership & RBAC roles | `id`, `household_id` -> `households.id`, `user_id` -> `users.id`, `display_name`, `email`, `role` (`owner` \| `member`), `joined_at` |
| `custom_categories` | Household ingredient categories | `id`, `household_id`, `name`, `icon`, `color` (`#RRGGBB`), `is_default` |
| `custom_units` | Measurement units & conversion factors | `id`, `household_id`, `name`, `abbreviation`, `unit_type`, `to_base_factor`, `is_default` |
| `ingredients` | Pantry inventory items | `id`, `household_id`, `name`, `normalized_name`, `category`, `quantity`, `unit`, `min_quantity`, `purchase_date`, `expiry_date`, `brand`, `storage_location`, `image_url`, `notes`, `estimated_unit_price`, `status` |
| `inventory_transactions` | Quantity & consumption ledger | `id`, `household_id`, `ingredient_id`, `action`, `quantity_delta`, `unit`, `estimated_value`, `reason`, `performed_by`, `created_at` |
| `recipes` | Starter (32 seeded) & custom recipes | `id`, `household_id`, `title`, `slug` (unique), `description`, `cuisine`, `meal_type`, `difficulty`, `prep_time_minutes`, `cook_time_minutes`, `servings`, `dietary_tags` (JSON), `image_url`, `is_starter`, `created_by` |
| `recipe_ingredients` | Normalized recipe ingredients | `id`, `recipe_id` -> `recipes.id` (cascade), `ingredient_name`, `normalized_name`, `quantity`, `unit`, `is_optional`, `substitutes` (JSON) |
| `recipe_instructions` | Ordered cooking steps | `id`, `recipe_id` -> `recipes.id` (cascade), `step_number`, `instruction_text`, `duration_minutes` |
| `favourite_recipes` | User/household recipe bookmarks | `id`, `household_id`, `user_id`, `recipe_id` -> `recipes.id` |
| `grocery_lists` | Shopping lists | `id`, `household_id`, `name`, `is_active`, `created_at` |
| `grocery_items` | Shopping checklist & purchase history | `id`, `grocery_list_id`, `household_id`, `name`, `normalized_name`, `category`, `quantity`, `unit`, `estimated_price`, `purchased`, `purchased_at`, `purchase_count`, `source_type`, `source_ref` |
| `meal_plans` | Weekly meal schedule | `id`, `household_id`, `plan_date`, `day_of_week`, `meal_slot`, `recipe_id` -> `recipes.id`, `custom_meal_name`, `servings`, `completed`, `completed_at`, `notes` |
| `food_waste_records` | Discarded / expired / donated tracking | `id`, `household_id`, `ingredient_id`, `ingredient_name`, `category`, `quantity`, `unit`, `disposal_type`, `reason`, `estimated_cost`, `recorded_at` |
| `activity_logs` | Chronological audit log | `id`, `household_id`, `user_id`, `actor_name`, `event_type`, `entity_type`, `entity_id`, `summary`, `metadata_json`, `created_at` |
