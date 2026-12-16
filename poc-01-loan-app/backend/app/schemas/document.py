from pydantic import BaseModel, field_validator
from datetime import datetime
from app.models.document import DocumentType


class CreateDocumentSchema(BaseModel):
    application_id: int
    doc_type: DocumentType
    file_name: str
    file_available: bool = False

    @field_validator("file_name")
    @classmethod
    def validate_file_name(cls, v):
        if len(v) > 255:
            raise ValueError("File name must be at most 255 characters")
        return v


class DocumentResponse(BaseModel):
    id: int
    application_id: int
    doc_type: DocumentType
    file_name: str
    uploaded_at: datetime
    verified: bool

    model_config = {"from_attributes": True}
