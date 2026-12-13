"""Emergency SOS Communication, Store-and-Forward Retry, Priority Override, and Logs APIs."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import CommunicationLog, EmergencyRequest, Subscriber
from app.schemas import (
    CommunicationLogRead,
    EmergencyRequestRead,
    EmergencySOSCreate,
    PriorityOverrideRequest,
)
from app.services.simulation_engine import retry_emergency_request, transmit_emergency_message

router = APIRouter(prefix="/api/emergency", tags=["Emergency Communication"])


@router.get("/requests", response_model=list[EmergencyRequestRead])
def list_emergency_requests(db: Session = Depends(get_db)):
    return db.query(EmergencyRequest).order_by(EmergencyRequest.created_at.desc()).all()


@router.post("/send")
def send_emergency_message(payload: EmergencySOSCreate, db: Session = Depends(get_db)):
    try:
        req, log = transmit_emergency_message(db, payload)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {
        "emergency_request": EmergencyRequestRead.model_validate(req),
        "transmission_log": CommunicationLogRead.model_validate(log),
    }


@router.post("/requests/{request_id}/retry")
def retry_message(request_id: int, db: Session = Depends(get_db)):
    req = db.query(EmergencyRequest).filter(EmergencyRequest.id == request_id).first()
    if req is None:
        raise HTTPException(status_code=404, detail="Emergency request not found.")
    log = retry_emergency_request(db, req)
    return {
        "emergency_request": EmergencyRequestRead.model_validate(req),
        "transmission_log": CommunicationLogRead.model_validate(log),
    }


@router.post("/requests/{request_id}/acknowledge", response_model=EmergencyRequestRead)
def acknowledge_request(request_id: int, db: Session = Depends(get_db)):
    req = db.query(EmergencyRequest).filter(EmergencyRequest.id == request_id).first()
    if req is None:
        raise HTTPException(status_code=404, detail="Emergency request not found.")
    req.transmission_status = "Acknowledged"
    if req.rescue_workflow_status == "SOS Received":
        req.rescue_workflow_status = "Acknowledged"
    sub = db.query(Subscriber).filter(Subscriber.id == req.subscriber_id).first()
    if sub and sub.rescue_status == "SOS Received":
        sub.rescue_status = "Acknowledged"
    db.commit()
    db.refresh(req)
    return req


@router.patch("/requests/{request_id}/priority", response_model=EmergencyRequestRead)
def override_priority(request_id: int, payload: PriorityOverrideRequest, db: Session = Depends(get_db)):
    req = db.query(EmergencyRequest).filter(EmergencyRequest.id == request_id).first()
    if req is None:
        raise HTTPException(status_code=404, detail="Emergency request not found.")
    req.priority_code = payload.priority_code
    req.priority_score = {"P1": 95.0, "P2": 70.0, "P3": 45.0, "P4": 20.0}[payload.priority_code]
    req.priority_overridden = True
    req.priority_rationale = payload.rationale or f"Manual operator priority override to {payload.priority_code}."
    sub = db.query(Subscriber).filter(Subscriber.id == req.subscriber_id).first()
    if sub:
        sub.emergency_priority = payload.priority_code
    db.commit()
    db.refresh(req)
    return req


@router.get("/logs", response_model=list[CommunicationLogRead])
def list_communication_logs(limit: int = 100, db: Session = Depends(get_db)):
    return (
        db.query(CommunicationLog)
        .order_by(CommunicationLog.created_at.desc())
        .limit(min(500, max(1, limit)))
        .all()
    )
