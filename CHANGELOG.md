# Changelog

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
