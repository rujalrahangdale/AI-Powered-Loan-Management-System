import structlog
from sqlalchemy.orm import Session, joinedload
from fastapi import HTTPException, status
from typing import Optional
from app.models.application import LoanApplication, ApplicationStatus, LoanType
from app.models.status_history import StatusHistory
from app.models.document import Document, DocumentType
from app.schemas.application import CreateApplicationSchema, StatusUpdateRequest
from app.schemas.document import CreateDocumentSchema
from pathlib import Path
import re
from app.utils.finance import calculate_emi

logger = structlog.get_logger()

APPLICATION_NOT_FOUND_MESSAGE = "Application not found"
MINIMUM_ANNUAL_INCOME = 300000

LOAN_INTEREST_RATES = {
    LoanType.personal: 12.0,
    LoanType.home: 8.5,
}

LOAN_TYPE_CAP = {
    LoanType.personal: 1500000,
    LoanType.home: 10000000,
}

REPAYMENT_CAPACITY_RATIO = {
    "salaried": 0.50,
    "self_employed": 0.45,
    "unemployed": 0.25,
}

# Valid status transitions
VALID_TRANSITIONS = {
    ApplicationStatus.not_eligible: [],
    ApplicationStatus.submitted: [ApplicationStatus.under_review],
    ApplicationStatus.under_review: [ApplicationStatus.approved, ApplicationStatus.rejected],
    ApplicationStatus.approved: [ApplicationStatus.disbursed],
    ApplicationStatus.rejected: [],
    ApplicationStatus.disbursed: [],
}


def validate_status_transition(current: ApplicationStatus, new: ApplicationStatus) -> bool:
    return new in VALID_TRANSITIONS.get(current, [])


def calculate_repayment_capacity(applicant, data: CreateApplicationSchema) -> dict:
    monthly_income = applicant.annual_income / 12 if applicant.annual_income else 0.0
    capacity_ratio = REPAYMENT_CAPACITY_RATIO.get(applicant.employment_status.value, 0.40)
    max_affordable_emi = monthly_income * capacity_ratio
    estimated_emi = calculate_emi(
        data.amount_requested,
        LOAN_INTEREST_RATES.get(data.loan_type, 12.0),
        data.tenure_months,
    )
    eligible = estimated_emi <= max_affordable_emi
    return {
        "eligible": eligible,
        "estimated_emi": estimated_emi,
        "max_affordable_emi": round(max_affordable_emi, 2),
        "monthly_income": round(monthly_income, 2),
        "capacity_ratio": capacity_ratio,
    }


def personal_loan_exceeds_60_month_capacity(applicant, data: CreateApplicationSchema) -> bool:
    if data.loan_type != LoanType.personal:
        return False
    monthly_income = applicant.annual_income / 12 if applicant.annual_income else 0.0
    capacity_ratio = REPAYMENT_CAPACITY_RATIO.get(applicant.employment_status.value, 0.40)
    max_affordable_emi = monthly_income * capacity_ratio
    emi_at_60_months = calculate_emi(data.amount_requested, LOAN_INTEREST_RATES[LoanType.personal], 60)
    return emi_at_60_months > max_affordable_emi


def generate_credit_score(annual_income: float, employment_status) -> int:
    income_component = min(180, int(annual_income / 1000))
    employment_component = {"salaried": 25, "self_employed": 10, "unemployed": -40}.get(
        getattr(employment_status, "value", employment_status), 0
    )
    return max(300, min(850, 540 + income_component + employment_component))


def create_application(db: Session, data: CreateApplicationSchema, user_email: str, enforce_user_eligibility: bool = False) -> LoanApplication:
    from app.models.applicant import Applicant
    applicant = db.query(Applicant).filter(Applicant.id == data.applicant_id).first()
    if not applicant:
        raise HTTPException(status_code=404, detail="Applicant not found")

    if float(applicant.annual_income or 0) < MINIMUM_ANNUAL_INCOME:
        raise HTTPException(
            status_code=400,
            detail="A minimum annual income of ₹3,00,000 is required for Personal and Home Loans",
        )

    if personal_loan_exceeds_60_month_capacity(applicant, data):
        raise HTTPException(
            status_code=400,
            detail="You are not eligible for this Personal Loan because it cannot be repaid within the maximum 60-month tenure.",
        )

    if enforce_user_eligibility:
        if applicant.email.lower() != user_email.lower():
            raise HTTPException(status_code=403, detail="You can only apply using your own applicant profile")
        existing_same_type = db.query(LoanApplication).filter(
            LoanApplication.applicant_id == applicant.id,
            LoanApplication.loan_type == data.loan_type,
        ).first()
        if existing_same_type:
            raise HTTPException(status_code=400, detail="You have already applied for this loan type.")
        current_credit_score = generate_credit_score(applicant.annual_income, applicant.employment_status)
        if applicant.credit_score != current_credit_score:
            applicant.credit_score = current_credit_score
            db.flush()
        if current_credit_score < 600:
            raise HTTPException(status_code=400, detail="A credit score of at least 600 is required for a new loan")
        income_limit = min((applicant.annual_income / 12) * 60, LOAN_TYPE_CAP.get(data.loan_type, 1500000))
        existing_amount = sum(
            float(existing.amount_requested or 0)
            for existing in db.query(LoanApplication).filter(
                LoanApplication.applicant_id == applicant.id,
                LoanApplication.status.in_([
                    ApplicationStatus.submitted,
                    ApplicationStatus.under_review,
                    ApplicationStatus.approved,
                    ApplicationStatus.disbursed,
                ]),
            ).all()
        )
        if float(data.amount_requested) + existing_amount > income_limit:
            raise HTTPException(
                status_code=400,
                detail=f"This application plus your existing loans exceeds your eligible exposure of {income_limit:.0f}",
            )

    repayment = calculate_repayment_capacity(applicant, data)
    if not repayment["eligible"] and not data.acknowledge_repayment_risk:
        raise HTTPException(
            status_code=400,
            detail="Repayment risk acknowledgement is required before submitting this application.",
        )

    application_data = data.model_dump(exclude={"acknowledge_repayment_risk"})
    initial_status = ApplicationStatus.submitted
    app = LoanApplication(**application_data, status=initial_status)
    db.add(app)
    db.flush()

    history_remarks = "Application submitted"
    if not repayment["eligible"]:
        history_remarks = (
            "Repayment risk acknowledged: estimated EMI "
            f"{repayment['estimated_emi']} exceeds recommended affordable EMI "
            f"{repayment['max_affordable_emi']}"
        )

    history = StatusHistory(
        application_id=app.id,
        old_status=None,
        new_status=initial_status,
        changed_by=user_email,
        remarks=history_remarks
    )
    db.add(history)
    db.commit()
    db.refresh(app)
    logger.info("application_created", application_id=app.id, loan_type=str(app.loan_type),
                amount=app.amount_requested, repayment_eligible=repayment["eligible"],
                estimated_emi=repayment["estimated_emi"],
                max_affordable_emi=repayment["max_affordable_emi"],
                poc_id="POC-01", phase=1, result="success")
    return app


def get_application(db: Session, application_id: int) -> LoanApplication:
    app = (
        db.query(LoanApplication)
        .options(
            joinedload(LoanApplication.applicant),
            joinedload(LoanApplication.status_history),
            joinedload(LoanApplication.documents),
        )
        .filter(LoanApplication.id == application_id)
        .first()
    )
    if not app:
        raise HTTPException(status_code=404, detail=APPLICATION_NOT_FOUND_MESSAGE)
    return app


def list_applications(
    db: Session,
    status_filter: Optional[ApplicationStatus] = None,
    loan_type_filter: Optional[LoanType] = None,
    page: int = 1,
    limit: int = 20,
    owner_email: Optional[str] = None,  # when set, restricts to apps created by this user
) -> dict:
    if limit > 100:
        limit = 100
    from app.models.status_history import StatusHistory
    query = db.query(LoanApplication)
    if owner_email:
        # initial submission entry has old_status=None; changed_by holds the creator's email
        query = query.join(
            StatusHistory,
            (StatusHistory.application_id == LoanApplication.id) & (StatusHistory.old_status.is_(None))
        ).filter(StatusHistory.changed_by == owner_email)
    if status_filter:
        query = query.filter(LoanApplication.status == status_filter)
    if loan_type_filter:
        query = query.filter(LoanApplication.loan_type == loan_type_filter)
    total = query.count()
    items = query.order_by(LoanApplication.submitted_at.desc()).offset((page - 1) * limit).limit(limit).all()
    return {"items": items, "total_count": total, "page": page, "limit": limit}


def update_status(db: Session, application_id: int, update: StatusUpdateRequest, user_email: str) -> LoanApplication:
    app = db.query(LoanApplication).filter(LoanApplication.id == application_id).first()
    if not app:
        raise HTTPException(status_code=404, detail=APPLICATION_NOT_FOUND_MESSAGE)

    if not validate_status_transition(app.status, update.new_status):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status transition from {app.status} to {update.new_status}"
        )

    old_status = app.status
    app.status = update.new_status

    history = StatusHistory(
        application_id=application_id,
        old_status=old_status,
        new_status=update.new_status,
        changed_by=user_email,
        remarks=update.remarks
    )
    db.add(history)
    db.commit()
    db.refresh(app)
    logger.info("status_updated", application_id=application_id, old_status=str(old_status),
                new_status=str(update.new_status), changed_by=user_email, poc_id="POC-01", phase=1, result="success")
    return app


def add_document(db: Session, application_id: int, data: CreateDocumentSchema, content: bytes | None = None) -> Document:
    app = db.query(LoanApplication).filter(LoanApplication.id == application_id).first()
    if not app:
        raise HTTPException(status_code=404, detail=APPLICATION_NOT_FOUND_MESSAGE)

    doc = Document(
        application_id=application_id,
        doc_type=data.doc_type,
        file_name=data.file_name,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    if content:
        upload_dir = Path(__file__).resolve().parents[2] / "uploads" / str(application_id)
        upload_dir.mkdir(parents=True, exist_ok=True)
        safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", data.file_name)
        file_path = upload_dir / f"{doc.id}_{safe_name}"
        file_path.write_bytes(content)
        doc.file_path = str(file_path)
        db.commit()
        db.refresh(doc)
    return doc


def get_documents(db: Session, application_id: int) -> list:
    return db.query(Document).filter(Document.application_id == application_id).all()


def get_document(db: Session, application_id: int, document_id: int) -> Document:
    document = db.query(Document).filter(
        Document.id == document_id,
        Document.application_id == application_id,
    ).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    return document


def replace_document_file(db: Session, application_id: int, document_id: int, file_name: str, content: bytes) -> Document:
    document = get_document(db, application_id, document_id)
    upload_dir = Path(__file__).resolve().parents[2] / "uploads" / str(application_id)
    upload_dir.mkdir(parents=True, exist_ok=True)
    safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", file_name)
    file_path = upload_dir / f"{document.id}_{safe_name}"
    file_path.write_bytes(content)
    document.file_name = file_name
    document.file_path = str(file_path)
    db.commit()
    db.refresh(document)
    return document
