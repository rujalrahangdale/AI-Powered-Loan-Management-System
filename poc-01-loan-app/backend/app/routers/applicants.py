from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.schemas.applicant import CreateApplicantSchema, ApplicantResponse
from app.services import applicant_service
from app.utils.auth import get_current_user

router = APIRouter()


@router.post("/", response_model=ApplicantResponse, status_code=201)
def create_applicant(
    data: CreateApplicantSchema,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    return applicant_service.create_applicant(db, data)


@router.get("/", response_model=List[ApplicantResponse])
def list_applicants(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    return applicant_service.list_applicants(db)


@router.get("/{applicant_id}", response_model=ApplicantResponse)
def get_applicant(
    applicant_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    return applicant_service.get_applicant(db, applicant_id)
