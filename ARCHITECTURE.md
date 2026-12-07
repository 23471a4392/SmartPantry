# SmartPantry Architecture

**Tagline:** Waste Less. Cook Smarter. Live Better.

## 1. System Overview

SmartPantry is a local-first, full-stack household food and kitchen management platform built with a **React + TypeScript** single-page application and a **FastAPI + SQLAlchemy + SQLite** backend. All intelligence features (recipe matching, expiry priority scoring, unit conversions, ingredient substitutions, duplicate detection, and waste analytics) execute locally with zero paid APIs or external dependencies.

```
+-------------------------------------------------------------------------+
|                       Frontend (React + TypeScript)                     |
|  Design System (Warm Editorial Light/Dark) | Recharts | Lucide Icons    |
|  Shared UI: StatCard, SkeletonCard, EmptyState, ConfirmDialog,          |
|             RecipeStepTimer, ExpiryBadge, CategoryBadge, LayoutShell    |
|  Pages: Dashboard, Inventory, Expiry, Recipes, Grocery, Meal Planner,   |
|         Analytics, Activity History, Household, Settings & Profile      |
+------------------------------------+------------------------------------+
                                     | REST JSON / CSV / Markdown / ICS
                                     | (Bearer Session Token Auth)
+------------------------------------v------------------------------------+
|                      Backend (FastAPI + Pydantic)                       |
|  Middleware: Security Headers (nosniff, X-Frame-Options, Referrer)      |
|  Routers: auth, dashboard, inventory, expiry, recipes, grocery,         |
|           meal_plans, analytics, activity, households, settings, search |
|  Services:                                                              |
|   - recipe_engine.py     (normalized matching, speed_label, expiry)     |
|   - expiry_service.py    (date buckets, window summaries, waste calc)   |
|   - intelligence.py      (substitutions, imperial/metric math, fuzzy)   |
|   - analytics_service.py (utilization %, savings, category efficiency)  |
|   - csv_service.py       (BOM/case import, dedup, formula safety)       |
+------------------------------------+------------------------------------+
                                     | SQLAlchemy 2.0 ORM
+------------------------------------v------------------------------------+
|                   SQLite Database (smartpantry.db)                      |
|  17 normalized tables + local uploaded ingredient media (/uploads)      |
+-------------------------------------------------------------------------+
```

## 2. Core Design Principles

1. **Connected Ecosystem**:
   - Inventory adjustments (`/adjust`, `/move-location`, `/cleanup-empty`) recalculate expiry alerts, low-stock notifications, value-at-risk metrics, and recipe match scores.
   - Cooking a recipe or completing a planned meal with deduction enabled updates inventory quantities and records `InventoryTransaction` + `ActivityLog` rows.
   - Missing ingredients from recipes or weekly meal plans flow directly into the active grocery list with duplicate merging.
   - Marking grocery items purchased optionally restocks the pantry and builds purchase frequency intelligence.
   - Marking items discarded or expired creates `FoodWasteRecord` entries that power Food Waste Analytics charts, efficiency ratios, and savings tips.

2. **Local Security & Role-Based Access Control (RBAC)**:
   - Passwords are hashed using `hashlib.scrypt` with per-user cryptographic salts, trimmed/validated via Pydantic v2 validators.
   - Sessions issue 256-bit random tokens stored hashed (`SHA-256`) in SQLite `sessions`, with active session listing and `logout-all` revocation.
   - Household roles (`owner` and `member`) are enforced server-side on household settings, member role updates (with sole-owner demotion guard), backup exports, data reset, and category/unit configuration.
   - HTTP responses attach `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and `Referrer-Policy: strict-origin-when-cross-origin`.

3. **Modular Growth Path**:
   - Domain logic lives in stateless `backend/app/services/*` modules separated from FastAPI routers and SQLAlchemy models.
   - Frontend separates typed API clients (`src/services/api.ts` handling JSON + CSV/Markdown/iCalendar responses), React contexts (`AuthContext`, `ThemeContext`, `ToastContext`), reusable UI primitives (`src/components/*`), and feature pages (`src/pages/*`).
