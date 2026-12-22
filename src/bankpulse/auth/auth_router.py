from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from bankpulse.core.database import get_db
from bankpulse.user.user_repository import UserRepository

from .auth_controller import Auth
from .auth_schema import (
    LoginSchema,
    RefreshTokenRequist,
    RefreshTokenResponse,
    TokenResponse,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenResponse)
def login(data: LoginSchema, db: Annotated[Session, Depends(get_db)]) -> TokenResponse:
    return Auth(repo=UserRepository(db)).login(data)


@router.post("/refresh", response_model=RefreshTokenResponse)
def refresh(
    data: RefreshTokenRequist, db: Annotated[Session, Depends(get_db)]
) -> RefreshTokenResponse:
    return Auth(repo=UserRepository(db)).GenerateRefreshToken(token=data)
