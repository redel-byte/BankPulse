from fastapi import HTTPException, status

from bankpulse.core.password_utils import verify_password
from bankpulse.core.security import create_access_token, verify_token
from bankpulse.user.user_model import UserStatus
from bankpulse.user.user_repository import UserRepository

from .auth_schema import (
    LoginSchema,
    RefreshTokenRequist,
    RefreshTokenResponse,
    TokenResponse,
)


class Auth:
    def __init__(self, repo: UserRepository) -> None:
        self.repo = repo

    def login(self, data: LoginSchema) -> TokenResponse:
        user = self.repo.get_by_email(str(data.email))
        if user is None or not verify_password(
            plain_password=data.password.get_secret_value(),
            stored_hash=user.password_hash,
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        if user.status != UserStatus.ACTIF:
            raise HTTPException(status_code=403, detail="User is blocked.")
        return TokenResponse(**create_access_token(user.id))

    def GenerateRefreshToken(self, token: RefreshTokenRequist) -> RefreshTokenResponse:
        try:
            payload = verify_token(token=token.refresh_token, token_type="refresh")
            user_id = int(payload["sub"])
        except (ValueError, TypeError, KeyError) as error:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired refresh token.",
                headers={"WWW-Authenticate": "Bearer"},
            ) from error

        user = self.repo.get_by_id(user_id)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired refresh token.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        if user.status != UserStatus.ACTIF:
            raise HTTPException(status_code=403, detail="User is blocked.")
        return RefreshTokenResponse.model_validate(
            create_access_token(user_id=user.id, login=False)
        )
