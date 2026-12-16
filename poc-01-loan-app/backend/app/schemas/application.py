from pydantic import BaseModel, field_validator
from typing import Optional, List
from datetime import datetime
from app.models.application import LoanType, ApplicationStatus
from app.schemas.applicant import ApplicantResponse


class CreateApplicationSchema(BaseModel):
    applicant_id: int
    loan_type: LoanType
    amount_requested: float
    tenure_months: int
    purpose: str
    acknowledge_repayment_risk: bool = False

    @field_validator("amount_requested")
    @classmethod
    def validate_amount(cls, v):
        if v < 10000 or v > 10000000:
            raise ValueError("Amount must be between 10,000 and 10,000,000")
        return v

    @field_validator("tenure_months")
    @classmethod
    def validate_tenure(cls, v):
        if v < 6 or v > 360:
            raise ValueError("Tenure must be between 6 and 360 months")
        return v

    @field_validator("loan_type")
    @classmethod
    def validate_loan_type(cls, v):
        if v.value == "auto":
            raise ValueError("Auto Loan is no longer available")
        return v


class StatusHistoryResponse(BaseModel):
    id: int
    old_status: Optional[ApplicationStatus]
    new_status: ApplicationStatus
    changed_by: str
    changed_at: datetime
    remarks: Optional[str]

    model_config = {"from_attributes": True}


class DocumentResponse(BaseModel):
    id: int
    doc_type: str
    file_name: str
    uploaded_at: datetime
    verified: bool

    model_config = {"from_attributes": True}


class ApplicationResponse(BaseModel):
    id: int
    applicant_id: int
    loan_type: LoanType
    amount_requested: float
    tenure_months: int
    purpose: str
    status: ApplicationStatus
    submitted_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ApplicationDetailResponse(BaseModel):
    id: int
    applicant_id: int
    loan_type: LoanType
    amount_requested: float
    tenure_months: int
    purpose: str
    status: ApplicationStatus
    submitted_at: datetime
    updated_at: datetime
    applicant: ApplicantResponse
    status_history: List[StatusHistoryResponse]
    documents: List[DocumentResponse]

    model_config = {"from_attributes": True}


class ApplicationListResponse(BaseModel):
    items: List[ApplicationResponse]
    total_count: int
    page: int
    limit: int


class StatusUpdateRequest(BaseModel):
    new_status: ApplicationStatus
    remarks: Optional[str] = None
