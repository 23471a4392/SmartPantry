from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import settings
from app.database import SessionLocal, get_db, init_db
from app.models import Recipe
from app.routers import activity, analytics, auth, dashboard, expiry, grocery, households, inventory, meal_plans, recipes
from app.seed import seed_demo_data_if_empty


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    db = SessionLocal()
    try:
        seed_demo_data_if_empty(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="SmartPantry API",
    description="Intelligent Household Food & Kitchen Management Platform API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    return response


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"detail": f"Internal server error: {str(exc)}"},
    )


app.mount("/uploads", StaticFiles(directory=settings.upload_dir), name="uploads")

app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(inventory.router)
app.include_router(expiry.router)
app.include_router(recipes.router)
app.include_router(grocery.router)
app.include_router(meal_plans.router)
app.include_router(analytics.router)
app.include_router(activity.router)
app.include_router(households.router)


@app.get("/api/health")
def health_check(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    starter_recipes = db.query(Recipe).filter(Recipe.is_starter.is_(True)).count()
    return {
        "status": "ok",
        "app": settings.app_name,
        "env": settings.app_env,
        "database": "connected",
        "starter_recipes": starter_recipes,
    }
