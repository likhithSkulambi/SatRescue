"""Engineering Link Budget Calculator, Sweeps, Orbit Comparison, and Experiment Persistence APIs."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import LinkBudgetRecord
from app.schemas import (
    ExperimentSaveSchema,
    LinkCalculationResult,
    LinkParametersInput,
    MultiHopLinkBudgetRequest,
    MultiHopLinkBudgetResponse,
    OrbitComparisonRequest,
    SweepRequest,
)
from app.services.link_budget import (
    compare_orbits,
    compute_link_budget,
    compute_parameter_sweep,
    evaluate_multihop_link_budget,
)

router = APIRouter(prefix="/api/link-budget", tags=["Link Budget"])


@router.post("/calculate-single", response_model=LinkCalculationResult)
def calculate_single_link(payload: LinkParametersInput):
    return compute_link_budget(payload)


@router.post("/calculate", response_model=MultiHopLinkBudgetResponse)
def calculate_multihop(payload: MultiHopLinkBudgetRequest, db: Session = Depends(get_db)):
    result = evaluate_multihop_link_budget(payload)
    if payload.save_record:
        if payload.is_baseline:
            db.query(LinkBudgetRecord).update({LinkBudgetRecord.is_baseline: False})
        rec = LinkBudgetRecord(
            satellite_id=payload.satellite_id,
            experiment_name=payload.experiment_name or "Unnamed Link Budget Run",
            is_baseline=payload.is_baseline,
            link_direction="bidirectional",
            uplink_margin_db=result.uplink.link_margin_db,
            downlink_margin_db=result.downlink.link_margin_db,
            gateway_margin_db=(
                result.gateway_feeder_downlink.link_margin_db if result.gateway_feeder_downlink else None
            ),
            end_to_end_margin_db=result.end_to_end_margin_db,
            overall_status=result.overall_status,
            input_params_json=payload.model_dump(exclude={"experiment_name", "save_record", "is_baseline", "notes"}),
            results_json=result.model_dump(
                exclude={
                    "uplink": {"formula_steps"},
                    "downlink": {"formula_steps"},
                    "gateway_feeder_downlink": {"formula_steps"},
                    "gateway_feeder_uplink": {"formula_steps"},
                }
            ),
            notes=payload.notes,
        )
        db.add(rec)
        db.commit()
        db.refresh(rec)
        result.saved_record_id = rec.id
    return result


@router.post("/sweep")
def parameter_sweep(payload: SweepRequest):
    if payload.stop <= payload.start:
        raise HTTPException(status_code=400, detail="Sweep 'stop' must be strictly greater than 'start'.")
    return {
        "parameter": payload.parameter,
        "points": compute_parameter_sweep(payload),
    }


@router.post("/compare-orbits")
def orbit_comparison(payload: OrbitComparisonRequest):
    return {"orbits": compare_orbits(payload)}


@router.get("/experiments", response_model=list[ExperimentSaveSchema])
def list_experiments(db: Session = Depends(get_db)):
    return db.query(LinkBudgetRecord).order_by(LinkBudgetRecord.created_at.desc()).all()


@router.delete("/experiments/{record_id}", status_code=204)
def delete_experiment(record_id: int, db: Session = Depends(get_db)):
    rec = db.query(LinkBudgetRecord).filter(LinkBudgetRecord.id == record_id).first()
    if rec is None:
        raise HTTPException(status_code=404, detail="Experiment record not found.")
    db.delete(rec)
    db.commit()
