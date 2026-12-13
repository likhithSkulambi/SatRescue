"""Rescue Team Management, Haversine Recommendation, Assignment, and Workflow APIs."""

from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import EmergencyRequest, RescueAssignment, RescueTeam, Subscriber
from app.schemas import (
    RescueAssignRequest,
    RescueAssignmentRead,
    RescueStatusUpdateRequest,
    RescueTeamCreate,
    RescueTeamRead,
)
from app.services.geometry import haversine_distance_km
from app.services.prioritization import recommend_rescue_teams

router = APIRouter(prefix="/api/rescue", tags=["Rescue Operations"])


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


@router.get("/teams", response_model=list[RescueTeamRead])
def list_rescue_teams(db: Session = Depends(get_db)):
    return db.query(RescueTeam).order_by(RescueTeam.id.asc()).all()


@router.post("/teams", response_model=RescueTeamRead, status_code=201)
def create_rescue_team(payload: RescueTeamCreate, db: Session = Depends(get_db)):
    count = db.query(RescueTeam).count()
    code = f"RT-KRN-{count + 1:02d}"
    while db.query(RescueTeam).filter(RescueTeam.team_code == code).first():
        count += 1
        code = f"RT-KRN-{count + 1:02d}"
    team = RescueTeam(team_code=code, rescue_status="Standby", **payload.model_dump())
    db.add(team)
    db.commit()
    db.refresh(team)
    return team


@router.get("/recommendations/{emergency_request_id}")
def get_team_recommendations(emergency_request_id: int, db: Session = Depends(get_db)):
    req = db.query(EmergencyRequest).filter(EmergencyRequest.id == emergency_request_id).first()
    if req is None:
        raise HTTPException(status_code=404, detail="Emergency request not found.")
    return {
        "emergency_request_id": req.id,
        "request_code": req.request_code,
        "emergency_type": req.emergency_type,
        "priority_code": req.priority_code,
        "candidates": recommend_rescue_teams(db, req),
    }


@router.get("/assignments", response_model=list[RescueAssignmentRead])
def list_assignments(db: Session = Depends(get_db)):
    return db.query(RescueAssignment).order_by(RescueAssignment.assigned_at.desc()).all()


@router.post("/assign", response_model=RescueAssignmentRead, status_code=201)
def assign_rescue_team(payload: RescueAssignRequest, db: Session = Depends(get_db)):
    req = db.query(EmergencyRequest).filter(EmergencyRequest.id == payload.emergency_request_id).first()
    if req is None:
        raise HTTPException(status_code=404, detail="Emergency request not found.")

    if payload.rescue_team_id is not None:
        team = db.query(RescueTeam).filter(RescueTeam.id == payload.rescue_team_id).first()
        if team is None:
            raise HTTPException(status_code=404, detail="Rescue team not found.")
    else:
        recs = recommend_rescue_teams(db, req)
        avail = [r for r in recs if r["availability"] == "Available"]
        if not avail:
            raise HTTPException(status_code=400, detail="No available rescue teams for auto-assignment.")
        team = db.query(RescueTeam).filter(RescueTeam.id == avail[0]["team_id"]).first()
        assert team is not None

    if team.availability not in {"Available"}:
        raise HTTPException(
            status_code=400,
            detail=f"Rescue team '{team.name}' is currently '{team.availability}'.",
        )

    dist_km = haversine_distance_km(req.latitude, req.longitude, team.latitude, team.longitude)

    assignment = RescueAssignment(
        emergency_request_id=req.id,
        rescue_team_id=team.id,
        straight_line_distance_km=round(dist_km, 2),
        status="Team Assigned",
        notes=payload.notes or "Dispatched via SatRescue Emergency Control Centre.",
    )
    db.add(assignment)

    team.availability = "Dispatched"
    team.rescue_status = "Team Assigned"
    team.assigned_emergency_id = req.id

    req.rescue_workflow_status = "Team Assigned"
    if req.transmission_status == "Delivered":
        req.transmission_status = "Acknowledged"

    sub = db.query(Subscriber).filter(Subscriber.id == req.subscriber_id).first()
    if sub:
        sub.rescue_status = "Team Assigned"
        sub.emergency_status = "Rescue In Progress"

    db.commit()
    db.refresh(assignment)
    return assignment


@router.patch("/assignments/{assignment_id}/status", response_model=RescueAssignmentRead)
def update_assignment_status(
    assignment_id: int, payload: RescueStatusUpdateRequest, db: Session = Depends(get_db)
):
    assignment = db.query(RescueAssignment).filter(RescueAssignment.id == assignment_id).first()
    if assignment is None:
        raise HTTPException(status_code=404, detail="Rescue assignment not found.")

    req = db.query(EmergencyRequest).filter(EmergencyRequest.id == assignment.emergency_request_id).first()
    team = db.query(RescueTeam).filter(RescueTeam.id == assignment.rescue_team_id).first()
    sub = db.query(Subscriber).filter(Subscriber.id == req.subscriber_id).first() if req else None

    assignment.status = payload.workflow_status
    if payload.notes:
        assignment.notes = payload.notes

    if req:
        req.rescue_workflow_status = payload.workflow_status
    if team:
        team.rescue_status = payload.workflow_status

    if payload.workflow_status == "Rescue In Progress":
        if team:
            team.availability = "Busy"
        if sub:
            sub.rescue_status = "Rescue In Progress"
            sub.emergency_status = "Rescue In Progress"
    elif payload.workflow_status == "Resolved":
        now = utcnow()
        assignment.resolved_at = now
        if req:
            req.resolved_at = now
            created = req.created_at
            if created.tzinfo is None:
                created = created.replace(tzinfo=timezone.utc)
            req.simulated_response_time_s = round(max(1.0, (now - created).total_seconds()), 2)
        if team:
            team.availability = "Available"
            team.rescue_status = "Standby"
            team.assigned_emergency_id = None
        if sub:
            sub.rescue_status = "Resolved"
            sub.emergency_status = "Resolved"
            sub.emergency_priority = "None"
    else:
        if sub:
            sub.rescue_status = payload.workflow_status

    db.commit()
    db.refresh(assignment)
    return assignment
