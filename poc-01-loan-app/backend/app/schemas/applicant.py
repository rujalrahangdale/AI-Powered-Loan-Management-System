from pydantic import BaseModel, EmailStr, field_validator
from typing import Optional
from datetime import datetime
from app.models.applicant import EmploymentStatus


class CreateApplicantSchema(BaseModel):
    name: str
    email: EmailStr
    phone: str
    credit_score: Optional[int] = None
    annual_income: float
    employment_status: EmploymentStatus

    @field_validator("credit_score")
    @classmethod
    def validate_credit_score(cls, v):
        if v is not None and (v < 300 or v > 900):
            raise ValueError("Credit score must be between 300 and 900")
        return v

    @field_validator("annual_income")
    @classmethod
    def validate_income(cls, v):
        if v <= 0:
            raise ValueError("Annual income must be positive")
        return v


class ApplicantResponse(BaseModel):
    id: int
    name: str
    email: str
    phone: str
    credit_score: Optional[int]
    annual_income: float
    employment_status: EmploymentStatus
    created_at: datetime

    model_config = {"from_attributes": True}
