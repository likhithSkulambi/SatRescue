"""Overview Dashboard & Simulation Analytics APIs."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.analytics import compute_dashboard_overview, compute_detailed_analytics

router = APIRouter(prefix="/api/analytics", tags=["Analytics & Dashboard"])


@router.get("/overview")
def get_dashboard_overview(db: Session = Depends(get_db)):
    return compute_dashboard_overview(db)


@router.get("/detailed")
def get_detailed_analytics(db: Session = Depends(get_db)):
    return compute_detailed_analytics(db)
