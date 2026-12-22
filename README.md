# SmartPantry

**Waste Less. Cook Smarter. Live Better.**

SmartPantry is a local-first household food and kitchen management platform built with **React + TypeScript**, **Tailwind CSS**, **Recharts**, **Python FastAPI**, **SQLAlchemy**, and **SQLite**.

## Core Modules

- **Dashboard**: Live KPIs (total ingredients, expiring soon + estimated value at risk, expired value, low-stock restock shortcuts, ready recipes, weekly planned/completed meals, wastage cost, pending grocery spend), consumption vs. wastage Recharts visualization, category breakdown, expiry alerts, and recommended recipes with date/category filters.
- **Smart Pantry Inventory**: Full CRUD across 13 categories and 5 storage locations, inline atomic quantity adjustments (`POST /adjust`), storage-zone summaries & transfers, depleted-row cleanup, duplicate detection & merge, image uploads (PNG/JPG/WEBP up to 5 MB with UUID sanitization), and formula-safe CSV export/import (UTF-8 BOM + duplicate row merging).
- **Expiry Tracker**: Priority buckets (`Expired`, `Today`, `Within 3 Days`, `Within 7 Days`, `Within 30 Days`, `Safe`), interactive calendar, location urgency summary, food safety advisory disclaimer, `Consume Today` & `Discard Expired` batch actions, rescue recipes, and downloadable waste-log CSV export.
- **Smart Recipe Recommendation Engine**: Local matching across **32 starter recipes** (Indian, South Indian, North Indian, Italian, Chinese, Mexican, Mediterranean, Continental) with availability percentage, metric & imperial unit conversions (`g`, `kg`, `oz`, `lb`, `ml`, `l`, `fl oz`, `pint`, `quart`, `tsp`, `tbsp`, `cup`), prep speed tiers (`Quick`, `Everyday`, `Slow`), cook history counts, local substitutions, serving scaling, print-friendly recipe view, step countdown timers, custom recipe CRUD, and cooking stock deduction.
- **Grocery Management**: Multiple lists (create, rename, duplicate, delete), inline `-`/`+` quantity steppers, category spend breakdown, frequent staples quick-queue, buy-and-stock pantry sync, Markdown checklist export, and print-friendly layout.
- **Weekly Meal Planner**: Monday–Sunday × 4 slots (`breakfast`, `lunch`, `snacks`, `dinner`), week duplication, day copy, expiring-first auto-fill dinners, weekly summary, grocery gap sync, completion toggle with optional stock deduction, and iCalendar (`.ics`) export.
- **Food Waste Analytics**: Recharts trends, category consumption vs. waste efficiency table, estimated food value saved, actionable waste reduction tips, CSV report export, and transparent financial estimation notes.
- **Pantry Activity History**: Chronological audit log with event/date/search filters, summary counts, and CSV export.
- **Household Management & Settings**: Multi-household isolation, `scrypt` password auth, active session management (`Sign Out All Sessions`), dietary preset chips, botanical avatar accent swatches, custom categories/units, owner-only full JSON household backup, `Ctrl+K` global search, and severity-tiered notifications.

## Seeded Local Accounts

| Role | Email | Password |
|---|---|---|
| Owner | `maya@smartpantry.local` | `SmartPantry123!` |
| Member | `arjun@smartpantry.local` | `MemberPass123!` |

## Setup & Installation (Windows)

Double-click **`START_WEBSITE.bat`** to launch both backend (`http://127.0.0.1:8000`) and frontend (`http://localhost:5173`), or run manually:

```powershell
# Backend
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

# Frontend
cd frontend
npm install
npm run dev
```

## Verification Suites

```powershell
# Backend: 89 Pytest unit & integration tests
pushd backend; .\.venv\Scripts\python.exe -m pytest -v; popd

# Frontend: TypeScript + Vite build and 18 Vitest tests (13 test files)
pushd frontend; npm run build; npm test; popd
```
