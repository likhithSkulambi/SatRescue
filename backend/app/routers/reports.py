"""Export & Report Generation APIs (CSV, JSON, Academic PDF Summary)."""

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import DisasterScenario, LinkBudgetRecord
from app.services.analytics import compute_detailed_analytics
from app.services.reports import (
    export_comm_logs_csv,
    export_rescue_assignments_csv,
    export_subscribers_csv,
    generate_pdf_summary,
)

router = APIRouter(prefix="/api/reports", tags=["Reports & Export"])


@router.get("/subscribers.csv")
def download_subscribers_csv(
    mask_identifiers: bool = Query(True, description="Mask simulated phone identifier suffix for privacy"),
    db: Session = Depends(get_db),
):
    if not settings.ALLOW_SENSITIVE_CSV_EXPORT:
        raise HTTPException(status_code=403, detail="Subscriber CSV export disabled by security configuration.")
    csv_text = export_subscribers_csv(db, mask_identifiers=mask_identifiers)
    return Response(
        content=csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=satrescue_subscribers.csv"},
    )


@router.get("/communication-logs.csv")
def download_comm_logs_csv(db: Session = Depends(get_db)):
    csv_text = export_comm_logs_csv(db)
    return Response(
        content=csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=satrescue_communication_logs.csv"},
    )


@router.get("/rescue-assignments.csv")
def download_rescue_csv(db: Session = Depends(get_db)):
    csv_text = export_rescue_assignments_csv(db)
    return Response(
        content=csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=satrescue_rescue_assignments.csv"},
    )


@router.get("/simulation-summary.json")
def download_simulation_json(db: Session = Depends(get_db)):
    analytics = compute_detailed_analytics(db)
    disasters = db.query(DisasterScenario).all()
    experiments = db.query(LinkBudgetRecord).order_by(LinkBudgetRecord.created_at.desc()).all()
    return {
        "project": "SatRescue – Satellite-Phone Emergency Network",
        "analytics": analytics,
        "disasters": [
            {
                "name": d.name,
                "disaster_type": d.disaster_type,
                "severity": d.severity,
                "terrestrial_outage_pct": d.terrestrial_outage_pct,
                "is_active": d.is_active,
            }
            for d in disasters
        ],
        "experiments": [
            {
                "id": e.id,
                "experiment_name": e.experiment_name,
                "is_baseline": e.is_baseline,
                "uplink_margin_db": e.uplink_margin_db,
                "downlink_margin_db": e.downlink_margin_db,
                "end_to_end_margin_db": e.end_to_end_margin_db,
                "overall_status": e.overall_status,
                "input_params": e.input_params_json,
                "results": e.results_json,
            }
            for e in experiments
        ],
    }


@router.get("/simulation-summary.pdf")
def download_simulation_pdf(db: Session = Depends(get_db)):
    pdf_bytes = generate_pdf_summary(db)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=SatRescue_Simulation_Summary.pdf"},
    )
