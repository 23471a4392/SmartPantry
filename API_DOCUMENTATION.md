# SmartPantry API Documentation

Interactive Swagger/OpenAPI documentation is automatically served at `http://127.0.0.1:8000/docs` when running the backend.

All endpoints under `/api/*` (except `/api/health`, `/api/auth/register`, `/api/auth/login`, `/api/auth/demo-accounts`) require `Authorization: Bearer <session_token>`.

## Endpoints Overview

### Authentication (`/api/auth`)
- `GET /api/auth/demo-accounts` — Lists seeded demo accounts (no passwords exposed).
- `POST /api/auth/register` — Creates user (`scrypt` password hash), household, default categories/units, and returns bearer token.
- `POST /api/auth/login` — Authenticates credentials and issues session token.
- `POST /api/auth/logout` — Revokes active session token.
- `GET /api/auth/me` — Returns current user profile, households, and active role.
- `PATCH /api/auth/profile` — Updates full name, theme preference, currency, or avatar color.
- `POST /api/auth/password` — Verifies current password and updates hash.

### Dashboard (`/api/dashboard`)
- `GET /api/dashboard?days=7&category=All` — Aggregates KPIs, consumption overview series, expiry alerts, recently added items, and top recommended recipes.

### Inventory (`/api/inventory`)
- `GET /api/inventory` — Filters (`search`, `category`, `storage_location`, `status`) and sorts (`expiry_asc`, `expiry_desc`, `quantity_asc`, `quantity_desc`, `name_asc`, `recent`).
- `POST /api/inventory` — Creates ingredient (or merges duplicate when `merge_duplicate=true`).
- `POST /api/inventory/check-duplicate` — Checks for matching normalized name + unit.
- `PATCH /api/inventory/{id}` — Updates fields/quantity and records `InventoryTransaction` + `ActivityLog`.
- `DELETE /api/inventory/{id}` — Removes ingredient and logs deletion.
- `GET /api/inventory/export/csv` — Exports available inventory as CSV.
- `POST /api/inventory/import/csv` — Validates and imports CSV rows, reporting per-row errors.
- `POST /api/inventory/upload-image` — Validates PNG/JPG/WEBP up to 5 MB and stores locally under `/uploads`.

### Expiry Tracker (`/api/expiry`)
- `GET /api/expiry?bucket=all&category=All` — Classifies ingredients into expiry buckets, calculates priority scores, provides calendar map, and includes safety disclaimer.
- `POST /api/expiry/{id}/action` — Applies `consumed`, `discarded`, `donated`, or `available`; updates stock and creates `FoodWasteRecord` when discarded/donated.

### Smart Recipes (`/api/recipes`)
- `GET /api/recipes` — Filters by `search`, `cuisine`, `meal_type`, `difficulty`, `dietary`, `max_prep_time`, `match_tier`, `favourites_only`.
- `GET /api/recipes/{id}?servings=N` — Returns recipe with scaled quantities, missing items, expiring ingredients used, and substitution hints.
- `POST /api/recipes` — Creates a custom household recipe.
- `POST /api/recipes/{id}/favourite` — Toggles favourite bookmark.
- `POST /api/recipes/{id}/cook` — Deducts matched ingredients from pantry and logs consumption.
- `POST /api/recipes/{id}/add-missing-to-grocery` — Adds missing ingredients to active grocery list with duplicate merging.

### Grocery Management (`/api/grocery`)
- `GET /api/grocery/lists` / `POST /api/grocery/lists` — Manage shopping lists.
- `GET /api/grocery/items` — Returns active list items, estimated spend, purchase history, frequent items, and smart restock suggestions.
- `POST /api/grocery/items` — Adds item (merges unpurchased duplicate name+unit).
- `PATCH /api/grocery/items/{id}` — Updates item, marks purchased, and optionally stocks into pantry (`add_to_pantry=true`).
- `DELETE /api/grocery/items/{id}` — Deletes grocery item.

### Weekly Meal Planner (`/api/meal-plans`)
- `GET /api/meal-plans?week_start=YYYY-MM-DD` — Fetches 7-day Monday–Sunday schedule.
- `POST /api/meal-plans` / `PATCH /api/meal-plans/{id}` / `DELETE /api/meal-plans/{id}` — Manage meal slots and mark meals completed.
- `POST /api/meal-plans/duplicate-week` — Copies a week's plan to another week.
- `GET /api/meal-plans/grocery-requirements` — Compares planned week ingredients vs. pantry stock.
- `POST /api/meal-plans/sync-missing-to-grocery` — Pushes missing weekly ingredients to active grocery list.
- `GET /api/meal-plans/suggestions` — Suggests high-match / expiring-rescue recipes.

### Analytics, Activity, Household & Settings
- `GET /api/analytics?days=30` — Returns consumption, waste, utilization %, category breakdown, and assumptions.
- `GET /api/activity` — Filterable chronological activity log.
- `GET /api/households/current`, `POST /api/households`, `PATCH /api/households/current` (owner), `POST/PATCH/DELETE /api/households/members` (owner).
- `GET/POST/DELETE /api/settings/categories` & `/api/settings/units`.
- `POST /api/settings/clear-household-data` (owner).
- `GET /api/search?q=...` — Global search across inventory, recipes, groceries, and activity.
- `GET /api/notifications` — Real-time derived expiry, low-stock, and meal alerts.
