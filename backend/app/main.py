"""FastAPI Application Entrypoint for SatRescue – Satellite-Phone Emergency Network."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import Base, SessionLocal, engine
from app.routers import (
    analytics,
    coverage,
    disaster,
    emergency,
    link_budget,
    reports,
    rescue,
    satellites,
    simulation,
    subscribers,
)
from app.seed import seed_database


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize SQLite tables and seed Karnataka demo data on startup."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.APP_TITLE,
    version=settings.APP_VERSION,
    description=(
        "Engineering simulation backend for SatRescue – Satellite-Phone Emergency Network: "
        "Link Budget Design, Spherical Visibility Coverage, Subscriber Location DB, "
        "Disaster Simulation, Emergency SOS Transmission, and Rescue Coordination."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(satellites.router)
app.include_router(link_budget.router)
app.include_router(subscribers.router)
app.include_router(disaster.router)
app.include_router(simulation.router)
app.include_router(coverage.router)
app.include_router(emergency.router)
app.include_router(rescue.router)
app.include_router(analytics.router)
app.include_router(reports.router)


@app.get("/api/health", tags=["System"])
def health_check():
    return {
        "status": "ok",
        "service": settings.APP_TITLE,
        "version": settings.APP_VERSION,
        "mode": "local_academic_simulation",
    }
