"""Centralized Simulation Control APIs (Start, Pause, Resume, Step, Reset, Status)."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import SimulationControlRequest, SimulationRunRead
from app.services.simulation_engine import (
    get_or_create_sim_run,
    recompute_network_state,
    reset_simulation,
    step_simulation,
)

router = APIRouter(prefix="/api/simulation", tags=["Simulation"])


@router.get("/status", response_model=SimulationRunRead)
def get_simulation_status(db: Session = Depends(get_db)):
    return get_or_create_sim_run(db)


@router.post("/start", response_model=SimulationRunRead)
def start_simulation(payload: SimulationControlRequest | None = None, db: Session = Depends(get_db)):
    run = get_or_create_sim_run(db)
    if payload:
        if payload.speed_multiplier is not None:
            run.speed_multiplier = payload.speed_multiplier
        if payload.random_seed is not None:
            run.random_seed = payload.random_seed
    run.status = "Running"
    db.commit()
    recompute_network_state(db)
    db.refresh(run)
    return run


@router.post("/pause", response_model=SimulationRunRead)
def pause_simulation(db: Session = Depends(get_db)):
    run = get_or_create_sim_run(db)
    run.status = "Paused"
    db.commit()
    db.refresh(run)
    return run


@router.post("/resume", response_model=SimulationRunRead)
def resume_simulation(db: Session = Depends(get_db)):
    run = get_or_create_sim_run(db)
    run.status = "Running"
    db.commit()
    db.refresh(run)
    return run


@router.post("/step")
def step_simulation_endpoint(payload: SimulationControlRequest | None = None, db: Session = Depends(get_db)):
    run = get_or_create_sim_run(db)
    if payload:
        if payload.speed_multiplier is not None:
            run.speed_multiplier = payload.speed_multiplier
        if payload.random_seed is not None:
            run.random_seed = payload.random_seed
        db.commit()
    dt = payload.step_seconds if (payload and payload.step_seconds) else 15.0
    result = step_simulation(db, base_dt_seconds=dt)
    db.refresh(run)
    return {"run": SimulationRunRead.model_validate(run), "step": result}


@router.post("/reset", response_model=SimulationRunRead)
def reset_simulation_endpoint(db: Session = Depends(get_db)):
    return reset_simulation(db)


@router.patch("/config", response_model=SimulationRunRead)
def update_simulation_config(payload: SimulationControlRequest, db: Session = Depends(get_db)):
    run = get_or_create_sim_run(db)
    if payload.speed_multiplier is not None:
        run.speed_multiplier = payload.speed_multiplier
    if payload.random_seed is not None:
        run.random_seed = payload.random_seed
    db.commit()
    db.refresh(run)
    return run
