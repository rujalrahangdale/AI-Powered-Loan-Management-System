from sqlalchemy import Column, Integer, String, DateTime, Enum, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
from app.models.application import ApplicationStatus


class StatusHistory(Base):
    __tablename__ = "status_history"

    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(Integer, ForeignKey("loan_applications.id"), nullable=False)
    old_status = Column(Enum(ApplicationStatus), nullable=True)  # null for initial submission
    new_status = Column(Enum(ApplicationStatus), nullable=False)
    changed_by = Column(String(150), nullable=False)  # user email
    changed_at = Column(DateTime(timezone=True), server_default=func.now())
    remarks = Column(String(1000), nullable=True)

    application = relationship("LoanApplication", back_populates="status_history")
