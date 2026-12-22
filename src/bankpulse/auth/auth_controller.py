from fastapi import HTTPException, status

from bankpulse.core.password_utils import verify_password
from bankpulse.core.security import create_access_token, verify_token
from bankpulse.user.user_model import UserStatus
from bankpulse.user.user_repository import UserRepository

from .auth_schema import LoginSchema, TokenResponse, RefreshTokenRequist, RefreshTokenResponse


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
            pyload = verify_token(token=token.refresh_token, token_type=token.token_type)
            user_id = pyload.get("sub")
            if not user_id:
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, )
            return RefreshTokenResponse.model_validate(create_access_token(user_id=user_id, login=False))
        except ValueError:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                          detail="Session espired",
                          )