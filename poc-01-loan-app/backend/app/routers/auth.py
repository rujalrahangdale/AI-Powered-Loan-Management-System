from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.user import UserRegister, UserLogin, UserResponse, TokenResponse
from app.services import auth_service
from app.utils.auth import get_current_user

router = APIRouter()


@router.post("/register", response_model=UserResponse, status_code=201)
def register(data: UserRegister, db: Session = Depends(get_db)):
    return auth_service.register_user(db, data)


@router.post("/login", response_model=TokenResponse)
def login(data: UserLogin, db: Session = Depends(get_db)):
    result = auth_service.login_user(db, data.email, data.password)
    return TokenResponse(access_token=result["token"], role=result["role"], name=result["name"])


@router.get("/me", response_model=UserResponse)
def current_user(current_user=Depends(get_current_user)):
    return current_user
