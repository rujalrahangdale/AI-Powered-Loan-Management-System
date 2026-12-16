import structlog
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.models.user import User, UserRole
from app.schemas.user import UserRegister
from app.utils.auth import hash_password, verify_password, create_access_token

logger = structlog.get_logger()

ADMIN_REGISTRATION_CODE = "ADMIN2026"


def register_user(db: Session, data: UserRegister) -> User:
    existing = db.query(User).filter(User.email == data.email).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,
                            detail="Email already registered")
    role = UserRole.loan_officer if data.admin_code == ADMIN_REGISTRATION_CODE else UserRole.applicant
    user = User(
        name=data.name,
        email=data.email,
        hashed_password=hash_password(data.password),
        role=role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    logger.info("user_registered", email=data.email, role=role.value, poc_id="POC-01", phase=1)
    return user


def login_user(db: Session, email: str, password: str) -> dict:
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(password, user.hashed_password):
        logger.warning("authentication_failed", reason="invalid_credentials",
                       poc_id="POC-01", phase=1)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="Invalid email or password")
    token = create_access_token({"sub": user.email, "role": user.role})
    logger.info("user_logged_in", email=email, poc_id="POC-01", phase=1)
    return {"token": token, "role": user.role.value, "name": user.name}
