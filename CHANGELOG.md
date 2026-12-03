# Changelog

## [1.0.0] - 2026-12-03
### Added
- Full-stack SmartPantry platform (FastAPI + SQLAlchemy + SQLite backend, React + TypeScript + Tailwind + Recharts frontend).
- 17 normalized database tables with local `scrypt` authentication, hashed session tokens, and household `owner`/`member` RBAC.
- Modules A–I: Dashboard, Smart Pantry Inventory (with CSV export/import, image upload, duplicate detection), Expiry Tracker (buckets, calendar, safety disclaimer), Local Smart Recipe Recommendation Engine (28 starter recipes, unit conversion, substitutions, cook deduction), Grocery Management (multi-list, smart suggestions, print-friendly view), Weekly Meal Planner (week duplication, grocery gap sync), Food Waste Analytics (interactive Recharts + explicit assumptions), Activity History, Household Management, Global Search, Notifications, and Light/Dark themes.
- Backend Pytest suite and Frontend Vitest suite + Windows launch scripts (`START_WEBSITE.bat`, `STOP_WEBSITE.bat`).
