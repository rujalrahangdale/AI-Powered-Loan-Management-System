from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.phase5_service import get_phase5_report, run_phase5_evaluation
from app.utils.auth import require_admin

router = APIRouter(prefix="/phase5", tags=["Phase 5 Multi-Agent"])


@router.post("/evaluate/{application_id}")
def evaluate_application(
    application_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_admin),
):
    _ = current_user
    report = run_phase5_evaluation(application_id, db)
    return {
        "status": "ok",
        "phase": 5,
        "application_id": application_id,
        "report": report,
    }


@router.get("/report/{application_id}")
def get_report(
    application_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_admin),
):
    _ = current_user
    report = get_phase5_report(application_id, db)
    return {
        "status": "ok",
        "phase": 5,
        "application_id": application_id,
        "report": report,
    }


@router.get("/health")
def phase5_health():
    return {
        "status": "ok",
        "phase": 5,
        "description": "LangGraph multi-agent underwriting pipeline",
        "agents": [
            "data_collector",
            "risk_assessor",
            "compliance_checker",
            "decision_maker",
        ],
    }
