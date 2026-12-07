# SmartPantry API Documentation

Interactive Swagger/OpenAPI documentation is automatically served at `http://127.0.0.1:8000/docs` when running the backend.

All endpoints under `/api/*` (except `/api/health`, `/api/auth/register`, `/api/auth/login`, `/api/auth/demo-accounts`) require `Authorization: Bearer <session_token>`.

## Endpoints Overview

### System & Health
- `GET /api/health` — Live service health check reporting `status`, SQLite `SELECT 1` connectivity (`database: "connected"`), and seeded starter recipe count (`starter_recipes`).

### Authentication (`/api/auth`)
- `GET /api/auth/demo-accounts` — Lists seeded demo accounts (no passwords exposed).
- `POST /api/auth/register` — Creates user (`scrypt` password hash), household, default categories/units, and returns bearer token.
- `POST /api/auth/login` — Authenticates credentials and issues session token.
- `POST /api/auth/logout` — Revokes active session token.
- `GET /api/auth/sessions` — Lists active sessions (`active_sessions_count`, `is_current`).
- `POST /api/auth/logout-all` — Revokes all user sessions (supports `keep_current=true` query param).
- `GET /api/auth/me` — Returns current user profile, households, and active role.
- `PATCH /api/auth/profile` — Updates full name, theme preference, currency, or avatar accent color.
- `POST /api/auth/password` — Verifies current password and updates hash.

### Dashboard (`/api/dashboard`)
- `GET /api/dashboard?days=7&category=All` — Aggregates KPIs, consumption overview series, expiry alerts, recently added items, and top recommended recipes.

### Inventory (`/api/inventory`)
- `GET /api/inventory` — Filters (`search`, `category`, `storage_location`, `status`, `low_stock_only`) and sorts (`expiry_asc`, `expiry_desc`, `quantity_asc`, `quantity_desc`, `name_asc`, `recent`).
- `GET /api/inventory/storage-summary` — Aggregates pantry item counts, total value, and soon-to-expire counts per storage location.
- `POST /api/inventory` — Creates ingredient (or merges duplicate when `merge_duplicate=true`).
- `POST /api/inventory/restock-low-to-grocery` — Queues low-stock inventory items onto the active grocery list.
- `POST /api/inventory/check-duplicate` — Checks for matching normalized name + unit.
- `PATCH /api/inventory/{id}` — Updates fields/quantity and records `InventoryTransaction` + `ActivityLog`.
- `DELETE /api/inventory/{id}` — Removes ingredient and logs deletion.
- `GET /api/inventory/export/csv` — Exports available inventory as CSV.
- `GET /api/inventory/template/csv` — Downloads formatted CSV import template with example row.
- `POST /api/inventory/import/csv` — Validates and imports CSV rows (BOM & case-insensitive headers), reporting per-row errors.
- `POST /api/inventory/upload-image` — Validates PNG/JPG/WEBP up to 5 MB and stores locally under `/uploads`.

### Expiry Tracker (`/api/expiry`)
- `GET /api/expiry?bucket=all&category=All` — Classifies ingredients into expiry buckets, calculates priority scores, provides calendar map, and includes safety disclaimer.
- `GET /api/expiry/rescue-recipes` — Recommends recipes prioritized by expiring pantry items.
- `POST /api/expiry/discard-expired` — Batch-discards expired inventory items and logs food waste records.
- `POST /api/expiry/{id}/action` — Applies `consumed`, `discarded`, `donated`, or `available`; updates stock and creates `FoodWasteRecord` when discarded/donated.

### Smart Recipes (`/api/recipes`)
- `GET /api/recipes` — Filters by `search`, `cuisine`, `meal_type`, `difficulty`, `dietary`, `max_prep_time`, `max_total_time`, `match_tier`, `favourites_only` and sorts via `sort_by`.
- `GET /api/recipes/{id}?servings=N` — Returns recipe with scaled quantities, missing items, expiring ingredients used, and substitution hints (`pantry_substitutes_count`).
- `POST /api/recipes` — Creates a custom household recipe.
- `DELETE /api/recipes/{id}` — Deletes a custom recipe (protects seeded starter recipes with 403).
- `POST /api/recipes/{id}/favourite` — Toggles favourite bookmark.
- `POST /api/recipes/{id}/cook` — Deducts matched ingredients from pantry and logs consumption.
- `POST /api/recipes/{id}/add-missing-to-grocery` — Adds missing ingredients to active grocery list with duplicate merging.

### Grocery Management (`/api/grocery`)
- `GET /api/grocery/lists`, `POST /api/grocery/lists`, `PATCH /api/grocery/lists/{list_id}`, `DELETE /api/grocery/lists/{list_id}` — Manage multiple shopping lists.
- `GET /api/grocery/items` — Returns active list items, estimated spend, purchase history, frequent items, and smart restock suggestions.
- `GET /api/grocery/estimate-breakdown` — Category-level estimated spend breakdown for active list items.
- `POST /api/grocery/items` — Adds item (merges unpurchased duplicate name+unit).
- `PATCH /api/grocery/items/{id}` — Updates item quantity/fields, marks purchased, and optionally stocks into pantry (`add_to_pantry=true`).
- `POST /api/grocery/items/stock-purchased` / `POST /api/grocery/items/clear-purchased` — Batch stock purchased items to pantry or clear purchased checklist entries.
- `DELETE /api/grocery/items/{id}` — Deletes grocery item.

### Weekly Meal Planner (`/api/meal-plans`)
- `GET /api/meal-plans?week_start=YYYY-MM-DD` — Fetches 7-day Monday–Sunday schedule.
- `GET /api/meal-plans/week-summary` — Summarizes planned/completed slots and pantry coverage for the week.
- `POST /api/meal-plans` / `PATCH /api/meal-plans/{id}` / `DELETE /api/meal-plans/{id}` — Manage meal slots and mark meals completed.
- `POST /api/meal-plans/copy-day` / `DELETE /api/meal-plans/clear-week` — Copy slots from one day to another or clear the active week.
- `POST /api/meal-plans/auto-fill` — Auto-populates open dinner slots with recipes using expiring ingredients.
- `POST /api/meal-plans/duplicate-week` — Copies a week's plan to another week.
- `GET /api/meal-plans/grocery-requirements` — Compares planned week ingredients vs. pantry stock.
- `POST /api/meal-plans/sync-missing-to-grocery` — Pushes missing weekly ingredients to active grocery list.
- `GET /api/meal-plans/suggestions` — Suggests high-match / expiring-rescue recipes.

### Analytics, Activity, Household & Settings
- `GET /api/analytics?days=30` & `GET /api/analytics/export/csv?days=30` — Consumption, waste, utilization %, `estimated_saved_cost`, `waste_reduction_tip`, `category_efficiency`, assumptions, and CSV export.
- `GET /api/activity`, `GET /api/activity/stats`, `GET /api/activity/export/csv` — Filterable chronological activity log, summary counts, and CSV audit export.
- `GET /api/households/summary`, `GET /api/households/current`, `POST /api/households`, `PATCH /api/households/current` (owner), `POST/PATCH/DELETE /api/households/members` (owner).
- `GET/POST/DELETE /api/settings/categories` & `/api/settings/units`.
- `GET /api/settings/export/json` (owner) — Exports full household data as JSON backup.
- `POST /api/settings/clear-household-data` (owner).
- `GET /api/search?q=...` — Global search across inventory, recipes (including `RecipeIngredient` matches), groceries, and activity with `total_hits`.
- `GET /api/notifications` — Real-time derived expiry, low-stock, and meal alerts.

### Hardening & Extended Endpoints (v1.2.0)
- `POST /api/inventory/{id}/adjust` — Atomic relative quantity adjustment with stock/transaction logging.
- `POST /api/inventory/cleanup-empty` — Prunes 0-quantity consumed/discarded pantry rows.
- `POST /api/inventory/{id}/move-location` — Moves item between storage zones with activity audit log.
- `POST /api/expiry/consume-today` — Consumes all items expiring on the current date.
- `GET /api/expiry/waste/export/csv` — Exports `FoodWasteRecord` audit history as CSV.
- `PATCH /api/recipes/{id}` — Edits custom household recipes while protecting starters (`403 Forbidden`).
- `POST /api/grocery/lists/{list_id}/duplicate` — Clones a grocery list with unpurchased items.
- `POST /api/grocery/items/add-frequent` — Re-queues top purchased staples without duplicates.
- `GET /api/grocery/export/markdown` — Exports category-grouped Markdown checklist.
- `POST /api/meal-plans/{id}/toggle-complete` — Toggles meal completion with optional stock deduction.
- `GET /api/meal-plans/export/ics` — Downloads Monday–Sunday schedule in iCalendar (`.ics`) format.
