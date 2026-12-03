# SmartPantry

**Waste Less. Cook Smarter. Live Better.**

SmartPantry is a local-first household food and kitchen management platform built with **React + TypeScript**, **Tailwind CSS**, **Recharts**, **Python FastAPI**, **SQLAlchemy**, and **SQLite**.

## Core Modules

- **Dashboard**: Real-time KPIs (total ingredients, expiring soon, expired, low-stock, ready recipes, estimated wastage, estimated grocery spend), consumption vs. wastage chart, upcoming expiry alerts, and recommended recipes with date and category filters.
- **Smart Pantry Inventory**: Full CRUD across 13 categories and 5 storage locations, inline quantity controls, duplicate detection & merge, image uploads (PNG/JPG/WEBP up to 5 MB), and validated CSV export/import.
- **Expiry Tracker**: Priority buckets (`Expired`, `Today`, `Within 3 Days`, `Within 7 Days`, `Within 30 Days`, `Safe`), interactive expiry calendar, food safety advisory disclaimer, and `Consumed` / `Discarded` / `Donated` / `Keep Available` actions.
- **Smart Recipe Recommendation Engine**: Local matching engine across 28 starter recipes (Indian, South Indian, North Indian, Italian, Chinese, Mexican, Mediterranean, Continental) with availability percentage, unit conversions, expiring-ingredient prioritization, local ingredient substitution suggestions, serving size scaling, one-click missing-to-grocery sync, and inventory deduction when cooked.
- **Grocery Management**: Multiple shopping lists, duplicate merging, category grouping, smart low-stock & staple suggestions, purchase history, buy-and-stock pantry flow, and print-friendly checklist view.
- **Weekly Meal Planner**: Interactive Monday–Sunday × 4 meal slots (`Breakfast`, `Lunch`, `Snacks`, `Dinner`), week navigation, week duplication, smart suggestions, and weekly grocery gap analysis.
- **Food Waste Analytics**: Interactive Recharts charts for consumption vs. wastage trends, most wasted categories, frequently consumed ingredients, and grocery spend with transparent financial estimation assumptions.
- **Pantry Activity History**: Chronological audit log with event type, date range, and search filters.
- **Household Management & RBAC**: Multiple households, `scrypt` password hashing, hashed session tokens, and server-enforced `owner` vs `member` role permissions.

## Seeded Local Accounts

| Role | Email | Password |
|---|---|---|
| Owner | `maya@smartpantry.local` | `SmartPantry123!` |
| Member | `arjun@smartpantry.local` | `MemberPass123!` |

You can also register a brand-new account and household directly from the Sign In screen.

## Quick Start (Windows)

Double-click **`START_WEBSITE.bat`** to start both the FastAPI backend (`http://127.0.0.1:8000`) and Vite frontend (`http://localhost:5173`), or run manually:

### 1. Backend
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

### 2. Frontend
```powershell
cd frontend
npm install
npm run dev
```

Open **`http://localhost:5173`** in your browser. Interactive OpenAPI docs are at **`http://127.0.0.1:8000/docs`**.

## Running Tests & Production Build

```powershell
# Backend tests
cd backend
.\.venv\Scripts\python.exe -m pytest -v

# Frontend type-check, build, and tests
cd frontend
npm run build
npm test
```

## Troubleshooting

- **Port 8000 or 5173 busy**: Run `STOP_WEBSITE.bat` or adjust the Vite proxy in `frontend/vite.config.ts`.
- **Reset local database**: Stop the backend, delete `backend/smartpantry.db`, and restart the backend to re-seed starter data automatically.
