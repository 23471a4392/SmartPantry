# Changelog

## [1.2.0] - 2026-12-07
### Added & Hardened
- **Security & Schema Hardening (Epic #39):** Whitespace & email normalization across auth/invites, `expiry_date >= purchase_date` validation, `#RRGGBB` hex checks, numeric/slot bounds across household/recipe/grocery/meal-plan schemas, HTTP security headers (`nosniff`, `DENY`, `Referrer-Policy`), and structured 404 JSON error verification.
- **Culinary Intelligence & CSV Safety (Epic #40):** Expanded culinary synonyms & pantry swaps, imperial fluid volume conversions (`fl oz`, `pint`, `quart`, `pinch`, `dash`), pantry valuation & upcoming-expiry summary helpers, case-insensitive dietary matching, `speed_label` recipe tiers, CSV intra-file duplicate merging, and spreadsheet formula-injection sanitization.
- **Operational APIs (Epic #41 & #42):** Dashboard category breakdown, expiring value-at-risk KPIs, and weekly meal counts; atomic inventory `/adjust`, `/move-location`, `/cleanup-empty`; expiry `/consume-today`, `by_location`, and waste CSV export; custom recipe `PATCH` + duplicate title check + cook counts; grocery list duplication, frequent restock, and Markdown export; meal plan toggle-complete & `.ics` export; sole-owner role guard; and notification severity counts.
- **Frontend UI & Bug Fixes (Epic #43):** `apiFetch` support for `text/markdown` and `text/calendar`, `StatCard` component, quick-clear search controls, `Ctrl+K` hint badge, Consume Today / Copy Markdown / Export `.ics` actions, recipe speed pills, notification severity counters, and Dashboard value-at-risk indicator.
- **Expanded Verification (Epics #44 & #45):** Verified **89 backend Pytest tests**, **18 frontend Vitest tests across 13 files**, TypeScript/Vite build, and updated architecture, schema, contributing, README, API, and testing docs.

## [1.1.0] - 2026-12-04
### Added
- **Authentication & Household UX:** Active session listing (`GET /api/auth/sessions`), `POST /api/auth/logout-all`, Sign Out All Sessions UI, botanical `avatar_color` swatch picker in Settings, interactive dietary preset chips in Household Management, household contribution summary strip, and owner-only full JSON household backup export (`GET /api/settings/export/json`).
- **Recipes & Kitchen Utilities:** Expanded seeded library to 32 multi-cuisine starter recipes, custom recipe deletion (`DELETE /api/recipes/{id}` protecting starters), recipe sorting & max total time filtering, `pantry_substitutes_count`, interactive `RecipeStepTimer` countdown per cooking step, and print-clean recipe cards.
- **Pantry, Expiry & Grocery Workflows:** Low-stock filter & bulk low-stock-to-grocery restock, storage zone inventory summary cards, expiry batch discard, CSV import template download, UTF-8 BOM & mixed-case CSV header normalization, Expiry Rescue suggestions panel, grocery list rename/delete, batch stock/clear purchased items, inline checklist quantity steppers, and category spend breakdown.
- **Meal Planner, Analytics & Activity:** Week summary metrics, day copy, clear-week, expiring-first auto-fill, analytics CSV report export, category consumption efficiency breakdown, estimated food value saved (`estimated_saved_cost`) with waste reduction tips, activity audit stats/CSV export, global search `RecipeIngredient` matching, and live DB connectivity + starter recipe diagnostics in `/api/health`.
- **UI & Verification:** Responsive mobile quick-nav bar, `SkeletonCard` & `EmptyState` components, warm sage `:focus-visible` accessibility outlines, `ConfirmDialog` Escape key dismissal, and expanded verification suites (44 backend Pytest tests, 9 frontend Vitest tests).

## [1.0.0] - 2026-12-03
### Added
- Full-stack SmartPantry platform (FastAPI + SQLAlchemy + SQLite backend, React + TypeScript + Tailwind + Recharts frontend).
- 17 normalized database tables with local `scrypt` authentication, hashed session tokens, and household `owner`/`member` RBAC.
- Modules A–I: Dashboard, Smart Pantry Inventory (with CSV export/import, image upload, duplicate detection), Expiry Tracker (buckets, calendar, safety disclaimer), Local Smart Recipe Recommendation Engine (starter recipes, unit conversion, substitutions, cook deduction), Grocery Management (multi-list, smart suggestions, print-friendly view), Weekly Meal Planner (week duplication, grocery gap sync), Food Waste Analytics (interactive Recharts + explicit assumptions), Activity History, Household Management, Global Search, Notifications, and Light/Dark themes.
- Backend Pytest suite and Frontend Vitest suite + Windows launch scripts (`START_WEBSITE.bat`, `STOP_WEBSITE.bat`).
