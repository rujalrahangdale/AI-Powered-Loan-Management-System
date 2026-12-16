import structlog
import time
from fastapi import APIRouter, Depends, Query, HTTPException, UploadFile, File
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import Optional
from app.database import get_db
from app.models.application import ApplicationStatus, LoanType
from app.schemas.application import (
    ApplicationResponse, ApplicationDetailResponse, ApplicationListResponse,
    CreateApplicationSchema, StatusUpdateRequest
)
from app.schemas.document import CreateDocumentSchema, DocumentResponse
from app.services import application_service
from app.utils.auth import get_current_user, require_admin

router = APIRouter()
logger = structlog.get_logger()


@router.post("/", response_model=ApplicationResponse, status_code=201)
async def create_application(
    data: CreateApplicationSchema,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    start = time.time()
    log = logger.bind(operation="create_application", user=current_user.email,
                      poc_id="POC-01", phase=1)
    log.info("create_application_started", loan_type=str(data.loan_type), amount=data.amount_requested)
    app = application_service.create_application(
        db,
        data,
        current_user.email,
        enforce_user_eligibility=current_user.role.value == "applicant",
    )
    log.info("create_application_completed",
             application_id=app.id,
             duration_ms=int((time.time() - start) * 1000),
             status="success")
    return app


@router.get("/", response_model=ApplicationListResponse)
async def list_applications(
    status: Optional[str] = Query(None),
    loan_type: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    status_filter = None
    if status:
        try:
            status_filter = ApplicationStatus(status)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid status: {status}")

    loan_type_filter = None
    if loan_type:
        try:
            loan_type_filter = LoanType(loan_type)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid loan_type: {loan_type}")

    result = application_service.list_applications(
        db, status_filter, loan_type_filter, page, limit,
        owner_email=current_user.email if current_user.role.value == "applicant" else None,
    )
    return result


@router.get("/{application_id}", response_model=ApplicationDetailResponse)
async def get_application(
    application_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    log = logger.bind(operation="get_application", application_id=application_id,
                      poc_id="POC-01", phase=1)
    app = application_service.get_application(db, application_id)
    # Sort status_history by changed_at ascending
    app.status_history = sorted(app.status_history, key=lambda h: h.changed_at)
    log.info("application_retrieved", application_id=application_id)
    return app


@router.patch("/{application_id}/status")
async def update_status(
    application_id: int,
    update: StatusUpdateRequest,
    db: Session = Depends(get_db),
    current_user=Depends(require_admin),  # loan_officer or branch_manager only
):
    start = time.time()
    application_service.update_status(db, application_id, update, current_user.email)
    logger.info("status_update_api",
                application_id=application_id,
                new_status=str(update.new_status),
                duration_ms=int((time.time() - start) * 1000),
                poc_id="POC-01", phase=1)
    return {"message": "Status updated successfully", "application_id": application_id,
            "new_status": update.new_status}


@router.post("/{application_id}/documents", response_model=DocumentResponse, status_code=201)
async def upload_document(
    application_id: int,
    doc_type: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    data = CreateDocumentSchema(
        application_id=application_id,
        doc_type=doc_type,
        file_name=file.filename or "document",
    )
    doc = application_service.add_document(db, application_id, data, await file.read())
    return doc


@router.get("/{application_id}/documents", response_model=list)
async def list_documents(
    application_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    return application_service.get_documents(db, application_id)


@router.get("/{application_id}/documents/{document_id}/view")
async def view_document(
    application_id: int,
    document_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_admin),
):
    document = application_service.get_document(db, application_id, document_id)
    if not document.file_path:
        raise HTTPException(status_code=404, detail="This document has no stored file preview")
    media_type = "application/pdf" if document.file_name.lower().endswith(".pdf") else "application/octet-stream"
    return FileResponse(document.file_path, filename=document.file_name, media_type=media_type)


@router.put("/{application_id}/documents/{document_id}/file", response_model=DocumentResponse)
async def replace_document_file(
    application_id: int,
    document_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user=Depends(require_admin),
):
    return application_service.replace_document_file(
        db, application_id, document_id, file.filename or "document", await file.read()
    )
