"""Satellite configuration and preset management API endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Satellite, SimulationRun
from app.schemas import SatelliteCreate, SatelliteRead, SatelliteUpdate
from app.services.geometry import orbital_period_seconds
from app.services.simulation_engine import recompute_network_state

router = APIRouter(prefix="/api/satellites", tags=["Satellites"])


@router.get("", response_model=list[SatelliteRead])
def list_satellites(db: Session = Depends(get_db)):
    return db.query(Satellite).order_by(Satellite.id.asc()).all()


@router.get("/active", response_model=SatelliteRead)
def get_active_satellite_endpoint(db: Session = Depends(get_db)):
    sat = db.query(Satellite).filter(Satellite.is_active.is_(True)).first()
    if sat is None:
        raise HTTPException(status_code=404, detail="No active satellite found.")
    return sat


@router.post("", response_model=SatelliteRead, status_code=201)
def create_satellite(payload: SatelliteCreate, db: Session = Depends(get_db)):
    existing = db.query(Satellite).filter(Satellite.name == payload.name).first()
    if existing:
        raise HTTPException(status_code=400, detail=f"Satellite '{payload.name}' already exists.")
    if payload.is_active:
        db.query(Satellite).update({Satellite.is_active: False})

    sat = Satellite(
        **payload.model_dump(),
        initial_latitude_deg=payload.latitude_deg,
        initial_longitude_deg=payload.longitude_deg,
        orbital_phase_deg=0.0,
    )
    db.add(sat)
    db.commit()
    db.refresh(sat)
    if sat.is_active:
        recompute_network_state(db)
    return sat


@router.patch("/{satellite_id}", response_model=SatelliteRead)
def update_satellite(satellite_id: int, payload: SatelliteUpdate, db: Session = Depends(get_db)):
    sat = db.query(Satellite).filter(Satellite.id == satellite_id).first()
    if sat is None:
        raise HTTPException(status_code=404, detail="Satellite not found.")

    data = payload.model_dump(exclude_unset=True)
    if data.get("is_active"):
        db.query(Satellite).filter(Satellite.id != satellite_id).update({Satellite.is_active: False})
        db.query(SimulationRun).update({SimulationRun.active_satellite_id: satellite_id})

    for key, val in data.items():
        setattr(sat, key, val)
    if "latitude_deg" in data:
        sat.initial_latitude_deg = data["latitude_deg"]
    if "longitude_deg" in data:
        sat.initial_longitude_deg = data["longitude_deg"]

    db.commit()
    db.refresh(sat)
    if sat.is_active:
        recompute_network_state(db)
    return sat


@router.post("/{satellite_id}/activate", response_model=SatelliteRead)
def activate_satellite(satellite_id: int, db: Session = Depends(get_db)):
    sat = db.query(Satellite).filter(Satellite.id == satellite_id).first()
    if sat is None:
        raise HTTPException(status_code=404, detail="Satellite not found.")
    db.query(Satellite).update({Satellite.is_active: False})
    sat.is_active = True
    db.query(SimulationRun).update({SimulationRun.active_satellite_id: sat.id})
    db.commit()
    recompute_network_state(db)
    db.refresh(sat)
    return sat


@router.get("/{satellite_id}/orbital-info")
def get_orbital_info(satellite_id: int, db: Session = Depends(get_db)):
    sat = db.query(Satellite).filter(Satellite.id == satellite_id).first()
    if sat is None:
        raise HTTPException(status_code=404, detail="Satellite not found.")
    period_s = orbital_period_seconds(sat.altitude_km)
    return {
        "satellite_id": sat.id,
        "name": sat.name,
        "orbit_type": sat.orbit_type,
        "altitude_km": sat.altitude_km,
        "orbital_period_minutes": round(period_s / 60.0, 2),
        "orbital_model": "Simplified Circular Keplerian Ground-Track (educational; not SGP4/SDP4).",
    }
