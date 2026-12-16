import structlog
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.models.applicant import Applicant
from app.schemas.applicant import CreateApplicantSchema

logger = structlog.get_logger()


def create_applicant(db: Session, data: CreateApplicantSchema) -> Applicant:
    existing = db.query(Applicant).filter(Applicant.email == data.email).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,
                            detail="Applicant with this email already exists")
    applicant_data = data.model_dump()
    if applicant_data.get("credit_score") is None:
        applicant_data["credit_score"] = generate_credit_score(
            applicant_data["annual_income"], applicant_data["employment_status"]
        )
    applicant = Applicant(**applicant_data)
    db.add(applicant)
    db.commit()
    db.refresh(applicant)
    logger.info("applicant_created", applicant_id=applicant.id, email=data.email,
                poc_id="POC-01", phase=1)
    return applicant


def generate_credit_score(annual_income: float, employment_status) -> int:
    income_component = min(180, int(annual_income / 50000))
    employment_component = {"salaried": 25, "self_employed": 10, "unemployed": -40}.get(
        getattr(employment_status, "value", employment_status), 0
    )
    return max(300, min(850, 600 + income_component + employment_component))


def get_applicant(db: Session, applicant_id: int) -> Applicant:
    applicant = db.query(Applicant).filter(Applicant.id == applicant_id).first()
    if not applicant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                            detail="Applicant not found")
    return applicant


def list_applicants(db: Session) -> list:
    return db.query(Applicant).all()
