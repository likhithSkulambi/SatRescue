"""Disaster Scenario Configuration, Presets, and Activation APIs."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import DisasterScenario, SimulationRun
from app.schemas import DisasterScenarioCreate, DisasterScenarioRead, DisasterScenarioUpdate
from app.services.simulation_engine import (
    apply_disaster_conditions,
    get_or_create_sim_run,
    recompute_network_state,
)

router = APIRouter(prefix="/api/disasters", tags=["Disasters"])

SEVERITY_PRESETS = {
    "Low": {
        "terrestrial_outage_pct": 35.0,
        "atmospheric_attenuation_db": 0.4,
        "rain_attenuation_db": 0.4,
        "obstruction_loss_db": 1.5,
        "sos_generation_rate_per_min": 0.4,
        "gateway_availability_pct": 100.0,
        "rescue_team_availability_pct": 100.0,
    },
    "Moderate": {
        "terrestrial_outage_pct": 65.0,
        "atmospheric_attenuation_db": 0.55,
        "rain_attenuation_db": 1.0,
        "obstruction_loss_db": 2.5,
        "sos_generation_rate_per_min": 0.9,
        "gateway_availability_pct": 100.0,
        "rescue_team_availability_pct": 85.0,
    },
    "Severe": {
        "terrestrial_outage_pct": 85.0,
        "atmospheric_attenuation_db": 0.7,
        "rain_attenuation_db": 2.2,
        "obstruction_loss_db": 4.0,
        "sos_generation_rate_per_min": 1.6,
        "gateway_availability_pct": 66.7,
        "rescue_team_availability_pct": 75.0,
    },
    "Critical": {
        "terrestrial_outage_pct": 98.0,
        "atmospheric_attenuation_db": 1.0,
        "rain_attenuation_db": 3.8,
        "obstruction_loss_db": 6.5,
        "sos_generation_rate_per_min": 2.8,
        "gateway_availability_pct": 33.4,
        "rescue_team_availability_pct": 60.0,
    },
}


@router.get("", response_model=list[DisasterScenarioRead])
def list_disasters(db: Session = Depends(get_db)):
    return db.query(DisasterScenario).order_by(DisasterScenario.id.asc()).all()


@router.get("/severity-presets")
def get_severity_presets():
    return SEVERITY_PRESETS


@router.post("", response_model=DisasterScenarioRead, status_code=201)
def create_disaster(payload: DisasterScenarioCreate, db: Session = Depends(get_db)):
    scenario = DisasterScenario(**payload.model_dump(), is_active=False)
    db.add(scenario)
    db.commit()
    db.refresh(scenario)
    return scenario


@router.patch("/{disaster_id}", response_model=DisasterScenarioRead)
def update_disaster(disaster_id: int, payload: DisasterScenarioUpdate, db: Session = Depends(get_db)):
    scenario = db.query(DisasterScenario).filter(DisasterScenario.id == disaster_id).first()
    if scenario is None:
        raise HTTPException(status_code=404, detail="Disaster scenario not found.")

    for key, val in payload.model_dump(exclude_unset=True).items():
        setattr(scenario, key, val)

    db.commit()
    if scenario.is_active:
        run = get_or_create_sim_run(db)
        apply_disaster_conditions(db, scenario, seed=run.random_seed)
        recompute_network_state(db)
    db.refresh(scenario)
    return scenario


@router.post("/{disaster_id}/activate", response_model=DisasterScenarioRead)
def activate_disaster(disaster_id: int, db: Session = Depends(get_db)):
    scenario = db.query(DisasterScenario).filter(DisasterScenario.id == disaster_id).first()
    if scenario is None:
        raise HTTPException(status_code=404, detail="Disaster scenario not found.")

    db.query(DisasterScenario).update({DisasterScenario.is_active: False})
    scenario.is_active = True
    run = get_or_create_sim_run(db)
    run.disaster_scenario_id = scenario.id
    apply_disaster_conditions(db, scenario, seed=run.random_seed)
    db.commit()
    recompute_network_state(db)
    db.refresh(scenario)
    return scenario


@router.post("/clear")
def clear_active_disaster(db: Session = Depends(get_db)):
    db.query(DisasterScenario).update({DisasterScenario.is_active: False})
    db.query(SimulationRun).update({SimulationRun.disaster_scenario_id: None})
    apply_disaster_conditions(db, None)
    db.commit()
    recompute_network_state(db)
    return {"status": "cleared", "message": "All subscribers restored to clear-sky baseline."}
