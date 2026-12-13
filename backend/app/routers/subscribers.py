"""Subscriber Location Database CRUD, Search/Filter, Location & Communication History APIs."""

from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import CommunicationLog, LocationHistory, Subscriber
from app.schemas import (
    CommunicationLogRead,
    LocationHistoryRead,
    LocationUpdateInput,
    SubscriberCreate,
    SubscriberRead,
    SubscriberUpdate,
)
from app.services.simulation_engine import recompute_network_state

router = APIRouter(prefix="/api/subscribers", tags=["Subscribers"])


@router.get("", response_model=list[SubscriberRead])
def list_subscribers(
    search: str | None = Query(None),
    comm_status: str | None = Query(None),
    emergency_priority: str | None = Query(None),
    region: str | None = Query(None),
    db: Session = Depends(get_db),
):
    query = db.query(Subscriber)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Subscriber.name.ilike(pattern),
                Subscriber.subscriber_code.ilike(pattern),
                Subscriber.phone_identifier.ilike(pattern),
                Subscriber.region_name.ilike(pattern),
            )
        )
    if comm_status:
        query = query.filter(Subscriber.communication_status == comm_status)
    if emergency_priority:
        query = query.filter(Subscriber.emergency_priority == emergency_priority)
    if region:
        query = query.filter(Subscriber.region_name.ilike(f"%{region}%"))
    return query.order_by(Subscriber.id.asc()).all()


@router.get("/{subscriber_id}", response_model=SubscriberRead)
def get_subscriber(subscriber_id: int, db: Session = Depends(get_db)):
    sub = db.query(Subscriber).filter(Subscriber.id == subscriber_id).first()
    if sub is None:
        raise HTTPException(status_code=404, detail="Subscriber not found.")
    return sub


@router.post("", response_model=SubscriberRead, status_code=201)
def create_subscriber(payload: SubscriberCreate, db: Session = Depends(get_db)):
    existing_pid = db.query(Subscriber).filter(Subscriber.phone_identifier == payload.phone_identifier).first()
    if existing_pid:
        raise HTTPException(status_code=400, detail="Phone identifier already registered.")

    count = db.query(Subscriber).count()
    code = f"SUB-KA-{count + 1:03d}"
    while db.query(Subscriber).filter(Subscriber.subscriber_code == code).first():
        count += 1
        code = f"SUB-KA-{count + 1:03d}"

    sub = Subscriber(
        subscriber_code=code,
        **payload.model_dump(),
        last_location_update=datetime.now(timezone.utc),
        is_demo=True,
    )
    db.add(sub)
    db.flush()

    db.add(
        LocationHistory(
            subscriber_id=sub.id,
            latitude=sub.latitude,
            longitude=sub.longitude,
            accuracy_m=sub.location_accuracy_m,
            location_status=sub.location_status,
            source="registration",
        )
    )
    db.commit()
    recompute_network_state(db)
    db.refresh(sub)
    return sub


@router.patch("/{subscriber_id}", response_model=SubscriberRead)
def update_subscriber(subscriber_id: int, payload: SubscriberUpdate, db: Session = Depends(get_db)):
    sub = db.query(Subscriber).filter(Subscriber.id == subscriber_id).first()
    if sub is None:
        raise HTTPException(status_code=404, detail="Subscriber not found.")
    for key, val in payload.model_dump(exclude_unset=True).items():
        setattr(sub, key, val)
    db.commit()
    recompute_network_state(db)
    db.refresh(sub)
    return sub


@router.delete("/{subscriber_id}", status_code=204)
def delete_subscriber(subscriber_id: int, db: Session = Depends(get_db)):
    sub = db.query(Subscriber).filter(Subscriber.id == subscriber_id).first()
    if sub is None:
        raise HTTPException(status_code=404, detail="Subscriber not found.")
    db.delete(sub)
    db.commit()


@router.post("/{subscriber_id}/location", response_model=SubscriberRead)
def update_subscriber_location(
    subscriber_id: int, payload: LocationUpdateInput, db: Session = Depends(get_db)
):
    sub = db.query(Subscriber).filter(Subscriber.id == subscriber_id).first()
    if sub is None:
        raise HTTPException(status_code=404, detail="Subscriber not found.")

    sub.latitude = payload.latitude
    sub.longitude = payload.longitude
    sub.location_accuracy_m = payload.accuracy_m
    sub.location_status = payload.location_status
    sub.last_location_update = datetime.now(timezone.utc)

    db.add(
        LocationHistory(
            subscriber_id=sub.id,
            latitude=payload.latitude,
            longitude=payload.longitude,
            accuracy_m=payload.accuracy_m,
            location_status=payload.location_status,
            source=payload.source,
        )
    )
    db.commit()
    recompute_network_state(db)
    db.refresh(sub)
    return sub


@router.get("/{subscriber_id}/location-history", response_model=list[LocationHistoryRead])
def get_location_history(subscriber_id: int, db: Session = Depends(get_db)):
    sub = db.query(Subscriber).filter(Subscriber.id == subscriber_id).first()
    if sub is None:
        raise HTTPException(status_code=404, detail="Subscriber not found.")
    return (
        db.query(LocationHistory)
        .filter(LocationHistory.subscriber_id == subscriber_id)
        .order_by(LocationHistory.recorded_at.desc())
        .all()
    )


@router.get("/{subscriber_id}/communication-history", response_model=list[CommunicationLogRead])
def get_communication_history(subscriber_id: int, db: Session = Depends(get_db)):
    sub = db.query(Subscriber).filter(Subscriber.id == subscriber_id).first()
    if sub is None:
        raise HTTPException(status_code=404, detail="Subscriber not found.")
    return (
        db.query(CommunicationLog)
        .filter(CommunicationLog.subscriber_id == subscriber_id)
        .order_by(CommunicationLog.created_at.desc())
        .all()
    )
