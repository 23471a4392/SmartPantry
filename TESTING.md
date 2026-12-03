# SmartPantry Testing Strategy & Coverage

## Test Suites

### 1. Backend Integration & Business Logic (`backend/tests/test_smartpantry.py`)
Runs against an isolated SQLite database via FastAPI `TestClient` and SQLAlchemy sessions.

Covers:
1. Authentication (`scrypt` password verification, session tokens) and RBAC (`owner` vs `member`, 401/403 enforcement).
2. Inventory CRUD (add, edit, inline quantity update, delete) and SQLite persistence verified across independent database sessions.
3. Expiry classification (`expired`, `today`, `within_3_days`, `within_7_days`, etc.) and food safety advisory disclaimer.
4. Expiry actions (`consumed`, `discarded`) updating stock and Food Waste Analytics metrics.
5. Local Recipe Recommendation Engine (100% ready detection, missing ingredient identification, adding missing items to grocery list).
6. Grocery workflow (adding, marking purchased, stocking into pantry).
7. Weekly Meal Planner (assigning recipes, computing weekly grocery requirements, syncing missing items).
8. CSV export and validated CSV import (valid + invalid rows).
9. Input validation (negative quantities, invalid upload MIME/extension) and empty-inventory household handling.

### 2. Frontend Component & UI Tests (`frontend/src/tests/app.test.tsx`)
Runs with Vitest + React Testing Library + jsdom.

Covers:
- Expiry status indicator rendering (`ExpiryBadge`).
- Authentication screen (`AuthScreen`) login/register mode toggle and local RBAC demo buttons.
- Authenticated workspace rendering (`DashboardPage` KPIs and sidebar navigation).

## Running All Tests

```powershell
# Backend
cd backend
.\.venv\Scripts\python.exe -m pytest -v

# Frontend
cd frontend
npm run build
npm test
```
