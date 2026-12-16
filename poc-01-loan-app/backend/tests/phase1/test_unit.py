"""
Phase 1 Unit Tests
TC-01-P1-UNIT-01 through TC-01-P1-UNIT-08
"""
import pytest
from pydantic import ValidationError


# TC-01-P1-UNIT-01: Create applicant with valid data
def test_create_applicant_valid(db_session):
    from app.schemas.applicant import CreateApplicantSchema
    from app.services.applicant_service import create_applicant

    data = CreateApplicantSchema(
        name="Priya Sharma",
        email="priya@example.com",
        phone="9876543210",
        credit_score=720,
        annual_income=600000.0,
        employment_status="salaried"
    )
    applicant = create_applicant(db_session, data)

    assert applicant.id is not None
    assert applicant.email == "priya@example.com"
    assert applicant.credit_score == 720
    assert applicant.created_at is not None


# TC-01-P1-UNIT-02: Reject invalid email format
def test_create_applicant_invalid_email():
    from app.schemas.applicant import CreateApplicantSchema

    with pytest.raises(ValidationError) as exc_info:
        CreateApplicantSchema(
            name="Test",
            email="not-an-email",
            phone="9876543210",
            annual_income=500000,
            employment_status="salaried"
        )
    assert "email" in str(exc_info.value).lower()


# TC-01-P1-UNIT-03: Calculate EMI correctly
def test_calculate_emi_correctly():
    from app.utils.finance import calculate_emi

    result = calculate_emi(principal=500000, annual_rate=12, tenure_months=36)
    assert 16597 <= result <= 16617, f"Expected ~16607, got {result}"


# TC-01-P1-UNIT-04: Validate loan amount bounds
@pytest.mark.parametrize("amount", [5000, 15000000, -100, 0])
def test_validate_loan_amount_bounds(amount):
    from app.schemas.application import CreateApplicationSchema

    with pytest.raises(ValidationError):
        CreateApplicationSchema(
            applicant_id=1,
            loan_type="personal",
            amount_requested=amount,
            tenure_months=24,
            purpose="Test"
        )


# TC-01-P1-UNIT-05: Accept valid status transition
def test_status_transition_valid():
    from app.services.application_service import validate_status_transition
    from app.models.application import ApplicationStatus

    result = validate_status_transition(
        ApplicationStatus.submitted,
        ApplicationStatus.under_review
    )
    assert result is True


# TC-01-P1-UNIT-06: Reject invalid status transition
def test_status_transition_invalid():
    from app.services.application_service import validate_status_transition
    from app.models.application import ApplicationStatus

    result = validate_status_transition(
        ApplicationStatus.approved,
        ApplicationStatus.submitted
    )
    assert result is False


# TC-01-P1-UNIT-07: Validate document type enum
def test_document_type_validation_invalid():
    from app.schemas.document import CreateDocumentSchema

    with pytest.raises(ValidationError):
        CreateDocumentSchema(
            application_id=1,
            doc_type="passport_copy",
            file_name="passport.pdf"
        )


def test_document_type_validation_valid():
    from app.schemas.document import CreateDocumentSchema

    doc = CreateDocumentSchema(
        application_id=1,
        doc_type="id_proof",
        file_name="aadhaar.pdf"
    )
    assert doc.doc_type == "id_proof"


# TC-01-P1-UNIT-08: Credit score range validation
@pytest.mark.parametrize("score", [1200, 100, -1, 0])
def test_credit_score_validation_invalid(score):
    from app.schemas.applicant import CreateApplicantSchema

    with pytest.raises(ValidationError):
        CreateApplicantSchema(
            name="Test",
            email="test@test.com",
            phone="9876543210",
            credit_score=score,
            annual_income=500000,
            employment_status="salaried"
        )
