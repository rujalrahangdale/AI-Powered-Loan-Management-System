from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db
from app.models.application import LoanApplication, ApplicationStatus, LoanType
from app.utils.auth import get_current_user, require_admin

router = APIRouter()


@router.get("/summary")
async def get_dashboard_summary(
    db: Session = Depends(get_db),
    current_user=Depends(require_admin),  # dashboard restricted to loan officers
):
    total_applications = db.query(LoanApplication).count()
    total_amount = db.query(func.sum(LoanApplication.amount_requested)).scalar() or 0.0

    by_status = {}
    for s in ApplicationStatus:
        count = db.query(LoanApplication).filter(LoanApplication.status == s).count()
        by_status[s.value] = count

    by_loan_type = {}
    for lt in LoanType:
        count = db.query(LoanApplication).filter(LoanApplication.loan_type == lt).count()
        by_loan_type[lt.value] = count

    return {
        "total_applications": total_applications,
        "total_amount_requested": total_amount,
        "by_status": by_status,
        "by_loan_type": by_loan_type,
    }
