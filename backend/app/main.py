from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.database.seed import seed_defaults
from app.database.session import SessionLocal, init_db
from app.routes import auth, budgets, catalog, expenses, groups, insights, trips, users


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings.validate()  # refuse to start with a missing/placeholder JWT secret
    init_db()
    with SessionLocal() as db:
        seed_defaults(db)
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for r in (
    auth.router,
    users.router,
    catalog.router,
    expenses.router,
    budgets.router,
    groups.router,
    trips.router,
    insights.router,
):
    app.include_router(r, prefix=settings.api_prefix)


@app.get(f"{settings.api_prefix}/health", tags=["system"])
def health_check():
    return {
        "status": "ok",
        "app": settings.app_name,
        "version": settings.app_version,
    }
