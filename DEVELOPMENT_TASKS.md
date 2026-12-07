# SmartPantry Development Tasks

All tasks are tracked truthfully against actual implemented and verified code in `23471a4392/SmartPantry`.

## Milestones & Epics
- [x] **Foundation (`v1.0.0`)**: 17 SQLAlchemy tables, local `scrypt` auth, RBAC, Modules A–I, editorial UI system, Windows launch scripts.
- [x] **PRs #9–#38 (`v1.1.0`)**: 32 starter recipes, session management, JSON backup export, avatar swatches, dietary chips, step timer, print recipe, analytics efficiency/savings, health diagnostics, and UI skeletons/empty states.
- [x] **Epic 1 (#39 — Validation & Security Hardening)**: Whitespace/email validation, purchase/expiry date order, `#RRGGBB` hex checks, household/recipe/grocery/meal-plan bounds, HTTP security headers, consistent 404 payloads.
- [x] **Epic 2 (#40 — Culinary Intelligence & CSV Hardening)**: Regional synonyms, condiment/sweetener swaps, fluid oz/pint/quart conversions, pantry valuation & expiry window helpers, prep speed labels, CSV duplicate merging & formula-injection protection.
- [x] **Epic 3 (#41 — Pantry, Expiry & Dashboard Operations)**: Dashboard category breakdown, value-at-risk, weekly meal KPIs, atomic `/adjust`, `/cleanup-empty`, `/move-location`, `/consume-today`, expiry location counts, and waste CSV export.
- [x] **Epic 4 (#42 — Recipes, Grocery, Planner & Alerts)**: Custom recipe editing & duplicate title checks, cook history counts, grocery list duplication, frequent restock, Markdown & iCalendar `.ics` exports, sole-owner demotion guard, notification severity counts.
- [x] **Epic 5 (#43 — Frontend UI & UX Polish)**: `StatCard` component, quick search clear, `Ctrl+K` hint, atomic stock stepper client, Consume Today button, `apiFetch` plain-text handling + Copy Markdown, `.ics` export button, speed pills, notification severity badges, Dashboard risk subtitle.
- [x] **Epic 6 (#44 — Comprehensive Verification Suites)**: Expanded test coverage to **89 backend Pytest tests** and **18 frontend Vitest tests** (including multi-household tenant isolation).
- [x] **Epic 7 (#45 — Architecture, Operations & Release v1.2.0 Docs)**: Updated `ARCHITECTURE.md`, `DATABASE_SCHEMA.md`, `CONTRIBUTING.md`, `README.md`, `API_DOCUMENTATION.md`, `TESTING.md`, `DEVELOPMENT_TASKS.md`, `CONTRIBUTOR_PROGRESS.md`, and `CHANGELOG.md`.
