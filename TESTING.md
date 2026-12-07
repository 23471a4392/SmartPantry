# SmartPantry Testing Strategy & Coverage

## Test Suites

### 1. Backend Unit & Integration Suite (`backend/tests/`, 89 tests)
Runs against isolated SQLite databases via FastAPI `TestClient`, SQLAlchemy sessions, and stateless unit suites.

- **Core E2E (`test_smartpantry.py`, 9 tests):** Auth/`scrypt` RBAC, inventory CRUD & persistence, expiry actions & waste analytics, recipe matching & cooking deduction, meal planner & grocery gap sync, CSV import/export, and batch stocking.
- **Validation & Security (`test_auth_validation.py`, `test_auth_case_sensitivity.py`, `test_avatar_validation.py`, `test_household_bounds.py`, `test_inventory_date_validation.py`, `test_recipe_validation.py`, `test_grocery_validation.py`, `test_meal_plan_validation.py`, `test_security_headers.py`, `test_error_responses.py`, `test_uploads_security.py`, `test_household_isolation.py`, `test_household_last_owner_guard.py`, `test_custom_settings_crud.py`):** Strict schema bounds, email trimming, date ordering, hex color validation, HTTP hardening headers, structured 404 errors, upload allowlist/UUID sanitization, and cross-household isolation.
- **Intelligence & Services (`test_intelligence_units.py`, `test_synonyms_expansion.py`, `test_substitutions_map.py`, `test_imperial_unit_conversions.py`, `test_pantry_valuation.py`, `test_fuzzy_ingredient_match.py`, `test_expiry_service_units.py`, `test_expiry_window_helper.py`, `test_csv_edge_cases.py`, `test_csv_duplicate_rows.py`, `test_csv_formula_safety.py`, `test_recipe_speed_labels.py`, `test_recipe_dietary_matching.py`, `test_starter_recipes_dataset.py`):** Normalization, substitutions, metric/imperial conversions, pantry valuation, expiry buckets/windows, CSV BOM/formula-safety/duplicate merging, and 32-recipe integrity.
- **Module Endpoints & Analytics (`test_dashboard_*.py`, `test_inventory_*.py`, `test_expiry_*.py`, `test_custom_recipe_*.py`, `test_recipe_*.py`, `test_grocery_*.py`, `test_meal_*.py`, `test_analytics_*.py`, `test_activity_*.py`, `test_auth_sessions.py`, `test_backup_export.py`, `test_notifications_severity.py`, `test_health_check.py`):** All dashboard KPIs, atomic adjusts, storage moves, cleanup, consume-today, waste CSV, custom recipe edit/delete/duplicate guards, cook history, Markdown/ICS exports, analytics breakdowns/savings, activity filters, and health diagnostics.

### 2. Frontend Component & UI Suite (`frontend/src/tests/`, 13 files, 18 tests)
Runs with Vitest + React Testing Library + jsdom:
- `app.test.tsx` (3 tests), `a11y.test.tsx` (2 tests), `stat_card.test.tsx`, `expiry_badge.test.tsx`, `category_art.test.tsx`, `toast_context.test.tsx`, `theme_context.test.tsx`, `formatters.test.ts` (3 tests), `layout_shortcuts.test.tsx`, `skeleton.test.tsx`, `empty_state.test.tsx`, `timer.test.tsx`, `recipe_print.test.tsx`.

## Running All Tests

```powershell
pushd backend; .\.venv\Scripts\python.exe -m pytest -v; popd
pushd frontend; npm run build; npm test; popd
```
