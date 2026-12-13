"""Network Coverage Map & Ground Gateway Management APIs."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import GroundGateway
from app.schemas import GroundGatewayRead, GroundGatewayUpdate
from app.services.simulation_engine import get_coverage_snapshot, recompute_network_state

router = APIRouter(prefix="/api/coverage", tags=["Coverage & Gateways"])


@router.get("/snapshot")
def coverage_snapshot(db: Session = Depends(get_db)):
    snap = get_coverage_snapshot(db)
    sat = snap["satellite"]
    return {
        "satellite": {
            "id": sat.id,
            "name": sat.name,
            "orbit_type": sat.orbit_type,
            "altitude_km": sat.altitude_km,
            "latitude_deg": sat.latitude_deg,
            "longitude_deg": sat.longitude_deg,
            "min_elevation_deg": sat.min_elevation_deg,
            "uplink_freq_ghz": sat.uplink_freq_ghz,
            "downlink_freq_ghz": sat.downlink_freq_ghz,
        }
        if sat
        else None,
        "footprint": snap["footprint"],
        "disaster": {
            "id": snap["disaster"].id,
            "name": snap["disaster"].name,
            "disaster_type": snap["disaster"].disaster_type,
            "severity": snap["disaster"].severity,
            "center_latitude": snap["disaster"].center_latitude,
            "center_longitude": snap["disaster"].center_longitude,
            "affected_radius_km": snap["disaster"].affected_radius_km,
            "terrestrial_outage_pct": snap["disaster"].terrestrial_outage_pct,
        }
        if snap["disaster"]
        else None,
        "gateways": [GroundGatewayRead.model_validate(g) for g in snap["gateways"]],
        "subscribers": [
            {
                "id": s.id,
                "subscriber_code": s.subscriber_code,
                "name": s.name,
                "region_name": s.region_name,
                "latitude": s.latitude,
                "longitude": s.longitude,
                "location_status": s.location_status,
                "last_location_update": s.last_location_update.isoformat(),
                "battery_percent": s.battery_percent,
                "communication_status": s.communication_status,
                "link_margin_db": s.link_margin_db,
                "received_power_dbw": s.received_power_dbw,
                "elevation_angle_deg": s.elevation_angle_deg,
                "terrestrial_signal_available": s.terrestrial_signal_available,
                "in_disaster_zone": s.in_disaster_zone,
                "emergency_status": s.emergency_status,
                "emergency_priority": s.emergency_priority,
                "rescue_status": s.rescue_status,
            }
            for s in snap["subscribers"]
        ],
        "rescue_teams": [
            {
                "id": t.id,
                "team_code": t.team_code,
                "name": t.name,
                "base_location": t.base_location,
                "latitude": t.latitude,
                "longitude": t.longitude,
                "availability": t.availability,
                "rescue_status": t.rescue_status,
            }
            for t in snap["rescue_teams"]
        ],
        "visibility_note": snap["visibility_note"],
    }


@router.get("/gateways", response_model=list[GroundGatewayRead])
def list_gateways(db: Session = Depends(get_db)):
    return db.query(GroundGateway).order_by(GroundGateway.id.asc()).all()


@router.patch("/gateways/{gateway_id}", response_model=GroundGatewayRead)
def update_gateway(gateway_id: int, payload: GroundGatewayUpdate, db: Session = Depends(get_db)):
    gw = db.query(GroundGateway).filter(GroundGateway.id == gateway_id).first()
    if gw is None:
        raise HTTPException(status_code=404, detail="Ground gateway not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(gw, k, v)
    db.commit()
    recompute_network_state(db)
    db.refresh(gw)
    return gw
