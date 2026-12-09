from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import enforce_api_rate_limit, get_current_user
from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import create_access_token, hash_password, sanitize_text, verify_password
from app.models.models import User
from app.schemas.auth import (
    AuthTokenResponse,
    UserLoginRequest,
    UserProfileUpdate,
    UserRegisterRequest,
    UserResponse,
)


router = APIRouter(prefix="/api/auth", tags=["Authentication"], dependencies=[Depends(enforce_api_rate_limit)])


@router.post("/register", response_model=AuthTokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    existing = db.query(User).filter(User.email == email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        )

    settings = get_settings()
    user = User(
        email=email,
        full_name=sanitize_text(payload.full_name, 150),
        hashed_password=hash_password(payload.password),
        organization=sanitize_text(payload.organization, 150) if payload.organization else None,
        role="investigator",
        preferred_demo_mode=settings.DEMO_MODE,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(str(user.id), user.email)
    return AuthTokenResponse(access_token=token, user=UserResponse.model_validate(user))


@router.post("/login", response_model=AuthTokenResponse)
def login(payload: UserLoginRequest, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated.",
        )

    token = create_access_token(str(user.id), user.email)
    return AuthTokenResponse(access_token=token, user=UserResponse.model_validate(user))


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return UserResponse.model_validate(current_user)


@router.patch("/me", response_model=UserResponse)
def update_me(
    payload: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None:
        current_user.full_name = sanitize_text(payload.full_name, 150)
    if payload.organization is not None:
        current_user.organization = sanitize_text(payload.organization, 150) or None
    if payload.preferred_demo_mode is not None:
        current_user.preferred_demo_mode = payload.preferred_demo_mode
    db.commit()
    db.refresh(current_user)
    return UserResponse.model_validate(current_user)
