# Contributing to SmartPantry

1. **Architecture Separation**:
   - Keep domain algorithms (`recipe_engine.py`, `expiry_service.py`, `intelligence.py`, `analytics_service.py`) in `backend/app/services/` independent of HTTP request handling.
   - Keep frontend API calls in `frontend/src/services/api.ts` and shared types in `frontend/src/types/index.ts`.
2. **Design System**:
   - Adhere strictly to the warm botanical palette (`#183D32`, `#A8B89A`, `#F7F1E5`, `#C66B4E`, `#D4AC63`, `#292B26`) across both Light and Dark themes. Never introduce generic blue-and-white styling.
3. **Quality Gates**:
   - Every new endpoint or algorithm change must include Pytest coverage.
   - Every frontend PR/change must pass `npm run build` (`tsc -b && vite build`) and `npm test`.
