# Contributing to SmartPantry

## Architectural Guidelines
1. **Service-Layer Separation**:
   - Keep domain algorithms (`recipe_engine.py`, `expiry_service.py`, `intelligence.py`, `analytics_service.py`, `csv_service.py`) in `backend/app/services/` decoupled from FastAPI route handlers.
   - Keep frontend API calls in `frontend/src/services/api.ts` and shared interfaces in `frontend/src/types/index.ts`.
2. **Routing & Validation**:
   - Always register static FastAPI sub-paths (e.g., `/cleanup-empty`, `/consume-today`, `/export/ics`) before parameterized integer routes (`/{id}`).
   - Enforce input bounds and whitespace checks in Pydantic v2 schemas (`backend/app/schemas/__init__.py`).
   - Protect multi-household isolation via `get_active_household_membership` and owner-only actions via `require_household_owner`.
3. **Design System**:
   - Use the warm botanical palette (`#183D32`, `#A8B89A`, `#F7F1E5`, `#C66B4E`, `#D4AC63`, `#292B26`) across Light and Dark themes. Never use blue-and-white styling.

## Branching & Pull Request Workflow
1. Branch from `main` using descriptive prefixes: `feat/...`, `fix/...`, `test/...`, `docs/...`.
2. Include automated Pytest (`backend/tests/`) or Vitest (`frontend/src/tests/`) tests isolating SQLite state via per-test module fixtures.
3. Verify all quality gates before opening or merging a PR:

```powershell
# Backend test suite
pushd backend
.\.venv\Scripts\python.exe -m pytest -v
popd

# Frontend type-check, bundle build, and Vitest suite
pushd frontend
npm run build
npm test
popd
```
