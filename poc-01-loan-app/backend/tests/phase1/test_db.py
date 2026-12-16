"""
Phase 1 Database Tests
TC-01-P1-DB-01 through TC-01-P1-DB-04
"""
import pytest


# TC-01-P1-DB-01: Application record persisted with correct fields
def test_application_created_in_db(db_session):
    from app.models.applicant import Applicant
    from app.models.application import LoanApplication, ApplicationStatus

    applicant = Applicant(
        name="DB Test",
        email="db@test.com",
        phone="1234567890",
        annual_income=500000,
        employment_status="salaried"
    )
    db_session.add(applicant)
    db_session.commit()

    app = LoanApplication(
        applicant_id=applicant.id,
        loan_type="personal",
        amount_requested=100000,
        tenure_months=12,
        purpose="Test"
    )
    db_session.add(app)
    db_session.commit()

    db_app = db_session.query(LoanApplication).filter(LoanApplication.id == app.id).first()
    assert db_app is not None
    assert db_app.status == ApplicationStatus.submitted
    assert db_app.amount_requested == 100000
    assert db_app.submitted_at is not None


# TC-01-P1-DB-02: Status history recorded on status change
def test_status_history_recorded(db_session):
    from app.models.applicant import Applicant
    from app.models.application import LoanApplication, ApplicationStatus
    from app.models.status_history import StatusHistory

    applicant = Applicant(
        name="History Test",
        email="history@test.com",
        phone="1234567890",
        annual_income=500000,
        employment_status="salaried"
    )
    db_session.add(applicant)
    db_session.commit()

    app = LoanApplication(
        applicant_id=applicant.id,
        loan_type="personal",
        amount_requested=50000,
        tenure_months=12,
        purpose="Test"
    )
    db_session.add(app)
    db_session.commit()

    history1 = StatusHistory(
        application_id=app.id,
        old_status=None,
        new_status=ApplicationStatus.submitted,
        changed_by="system",
        remarks="Submitted"
    )
    db_session.add(history1)
    db_session.commit()

    app.status = ApplicationStatus.under_review
    history2 = StatusHistory(
        application_id=app.id,
        old_status=ApplicationStatus.submitted,
        new_status=ApplicationStatus.under_review,
        changed_by="officer@test.com",
        remarks="Starting review"
    )
    db_session.add(history2)
    db_session.commit()

    records = db_session.query(StatusHistory).filter(
        StatusHistory.application_id == app.id
    ).all()
    assert len(records) == 2
    assert records[1].old_status == ApplicationStatus.submitted
    assert records[1].new_status == ApplicationStatus.under_review
    assert records[1].changed_by == "officer@test.com"


# TC-01-P1-DB-03: Document upload persisted and linked to application
def test_document_upload_persisted(db_session):
    from app.models.applicant import Applicant
    from app.models.application import LoanApplication
    from app.models.document import Document, DocumentType

    applicant = Applicant(
        name="Doc Test",
        email="doc@test.com",
        phone="1234567890",
        annual_income=500000,
        employment_status="salaried"
    )
    db_session.add(applicant)
    db_session.commit()

    app = LoanApplication(
        applicant_id=applicant.id,
        loan_type="home",
        amount_requested=2000000,
        tenure_months=120,
        purpose="House"
    )
    db_session.add(app)
    db_session.commit()

    doc = Document(
        application_id=app.id,
        doc_type=DocumentType.id_proof,
        file_name="aadhaar_card.pdf"
    )
    db_session.add(doc)
    db_session.commit()

    saved_doc = db_session.query(Document).filter(
        Document.application_id == app.id
    ).first()
    assert saved_doc is not None
    assert saved_doc.doc_type == DocumentType.id_proof
    assert saved_doc.verified is False
    assert saved_doc.file_name == "aadhaar_card.pdf"


# TC-01-P1-DB-04: Cascade delete removes documents
def test_cascade_delete_documents(db_session):
    from app.models.applicant import Applicant
    from app.models.application import LoanApplication
    from app.models.document import Document, DocumentType

    applicant = Applicant(
        name="Cascade Test",
        email="cascade@test.com",
        phone="1234567890",
        annual_income=500000,
        employment_status="salaried"
    )
    db_session.add(applicant)
    db_session.commit()

    app = LoanApplication(
        applicant_id=applicant.id,
        loan_type="personal",
        amount_requested=50000,
        tenure_months=12,
        purpose="Test"
    )
    db_session.add(app)
    db_session.commit()
    app_id = app.id

    for doc_type in [DocumentType.id_proof, DocumentType.income_proof]:
        doc = Document(application_id=app_id, doc_type=doc_type, file_name="test.pdf")
        db_session.add(doc)
    db_session.commit()

    assert db_session.query(Document).filter(Document.application_id == app_id).count() == 2

    db_session.delete(app)
    db_session.commit()

    assert db_session.query(Document).filter(Document.application_id == app_id).count() == 0
