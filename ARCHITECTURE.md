# SmartPantry Architecture

**Tagline:** Waste Less. Cook Smarter. Live Better.

## 1. System Overview

SmartPantry is a local-first, full-stack household food and kitchen management platform built with a **React + TypeScript** single-page application and a **FastAPI + SQLAlchemy + SQLite** backend. All intelligence features (recipe matching, expiry priority scoring, unit conversions, ingredient substitutions, duplicate detection, and waste analytics) execute locally with zero paid APIs or external dependencies.

```
+-------------------------------------------------------------------------+
|                       Frontend (React + TypeScript)                     |
|  Design System (Warm Editorial Light/Dark) | Recharts | Lucide Icons    |
|  Pages: Dashboard, Inventory, Expiry, Recipes, Grocery, Meal Planner,   |
|         Analytics, Activity History, Household, Settings & Profile      |
+------------------------------------+------------------------------------+
                                     | REST JSON + Multipart Uploads
                                     | (Bearer Session Token Auth)
+------------------------------------v------------------------------------+
|                      Backend (FastAPI + Pydantic)                       |
|  Routers: auth, dashboard, inventory, expiry, recipes, grocery,         |
|           meal_plans, analytics, activity, households, settings, search |
|  Services:                                                              |
|   - recipe_engine.py     (normalized matching, unit scaling, expiry)    |
|   - expiry_service.py    (date buckets, safety disclaimers, waste calc) |
|   - intelligence.py      (substitutions, duplicates, low-stock, tips)   |
|   - analytics_service.py (utilization %, spend & waste estimates)       |
|   - csv_service.py       (validated CSV export & import)                |
+------------------------------------+------------------------------------+
                                     | SQLAlchemy 2.0 ORM
+------------------------------------v------------------------------------+
|                   SQLite Database (smartpantry.db)                      |
|  17 normalized tables + local uploaded ingredient media (/uploads)      |
+-------------------------------------------------------------------------+
```

## 2. Core Design Principles

1. **Connected Ecosystem**:
   - Inventory changes automatically recalculate expiry alerts, low-stock notifications, and recipe match percentages.
   - Cooking a recipe deducts matched pantry ingredients, records inventory transactions, and updates activity logs.
   - Missing ingredients from recipes or weekly meal plans flow directly into the active grocery list with duplicate merging.
   - Marking grocery items purchased optionally restocks the pantry and builds purchase frequency intelligence.
   - Marking items discarded creates `FoodWasteRecord` entries that power the Food Waste Analytics charts.

2. **Local Role-Based Access Control (RBAC)**:
   - Passwords are hashed using `hashlib.scrypt` with per-user cryptographic salts.
   - Sessions issue 256-bit random tokens stored hashed (`SHA-256`) in SQLite `sessions`.
   - Household roles (`owner` and `member`) are enforced server-side on household profile edits, member management, data reset, and category/unit configuration.

3. **Modular Growth Path**:
   - Domain logic resides in stateless `backend/app/services/*` modules separated from FastAPI routers and SQLAlchemy models.
   - Frontend separates typed API clients (`src/services/api.ts`), state contexts (`AuthContext`, `ThemeContext`, `ToastContext`), reusable UI primitives (`src/components/ui/*`), and module pages (`src/pages/*`).
