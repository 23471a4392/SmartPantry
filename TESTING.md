# SmartPantry Testing Strategy & Coverage

## Test Suites

### 1. Backend Unit & Integration Suite (`backend/tests/`, 44 tests)
Runs against isolated SQLite databases via FastAPI `TestClient`, SQLAlchemy sessions, and direct service unit tests.

Covers:
1. **Core End-to-End Workflows (`test_smartpantry.py`, 9 tests):** Auth/`scrypt` + RBAC, inventory CRUD + persistence, expiry actions & waste analytics, recipe matching & cooking deductions, meal planning & grocery gap sync, CSV import/export, and batch grocery stocking.
2. **Intelligence & Service Unit Tests (`test_intelligence_units.py`, `test_expiry_service_units.py`, 6 tests):** Ingredient synonym/modifier normalization, unit conversion, in-pantry substitution hints, value estimation fallbacks, expiry buckets (`expired`, `today`, `within_3_days`, `within_7_days`, `within_30_days`, `safe`), and safety disclaimer.
3. **Auth, Profile, Household & Security (`test_auth_sessions.py`, `test_profile_preferences.py`, `test_household_preferences.py`, `test_household_summary.py`, `test_backup_export.py`, `test_uploads_security.py`, 6 tests):** Session listing & logout-all revocation, botanical avatar accent persistence, dietary preferences persistence, household contributor metrics, owner-only JSON backup RBAC, and image upload allowlist/size/UUID sanitization.
4. **Inventory, CSV & Search (`test_dashboard_metrics.py`, `test_inventory_low_stock.py`, `test_storage_summary.py`, `test_csv_edge_cases.py`, `test_expiry_and_template.py`, `test_expiry_rescue.py`, `test_global_search.py`, 8 tests):** Dashboard filters & low-stock quick restock, storage zone summaries, BOM & mixed-case CSV header handling, batch expiry discard, expiry-rescue recipe ranking, and ingredient-level global search.
5. **Recipes, Grocery, Meal Planner, Analytics, Activity & Health (`test_starter_recipes_dataset.py`, `test_custom_recipes_crud.py`, `test_recipe_filters.py`, `test_recipe_substitutes.py`, `test_grocery_list_ops.py`, `test_grocery_breakdown.py`, `test_grocery_stepper.py`, `test_meal_planner_ops.py`, `test_meal_week_summary.py`, `test_meal_autofill.py`, `test_analytics_export.py`, `test_analytics_breakdown.py`, `test_analytics_savings.py`, `test_activity_audit.py`, `test_health_check.py`, 15 tests):** 32-recipe dataset integrity, custom recipe deletion guards, grocery list CRUD & inline quantity stepping, meal auto-fill/copy-day/clear-week/summary, analytics CSV export, category efficiency, value saved projection, activity audit stats/CSV export, and live DB health diagnostics.

### 2. Frontend Component & UI Suite (`frontend/src/tests/`, 6 files, 9 tests)
Runs with Vitest + React Testing Library + jsdom.

Covers:
- `app.test.tsx` (3 tests): `ExpiryBadge`, `AuthScreen` login/register mode toggle & demo RBAC buttons, and authenticated `DashboardPage` rendering.
- `timer.test.tsx` (1 test): `RecipeStepTimer` start, countdown ticks, pause, and reset.
- `skeleton.test.tsx` (1 test): `SkeletonCard` placeholder rendering.
- `empty_state.test.tsx` (1 test): `EmptyState` rendering and action trigger.
- `recipe_print.test.tsx` (1 test): `RecipesPage` print recipe card action (`window.print()`).
- `a11y.test.tsx` (2 tests): `ConfirmDialog` `aria-modal` attributes and `Escape` key dismissal guards.

## Running All Tests

```powershell
# Backend (from Projects/SmartPantry)
pushd backend
.\.venv\Scripts\python.exe -m pytest -v
popd

# Frontend (from Projects/SmartPantry)
pushd frontend
npm run build
npm test
popd
```
