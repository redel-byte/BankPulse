from collections.abc import Generator
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from bankpulse.core.database import get_db
from bankpulse.core.security import verify_token
from bankpulse.role.role_model import RoleName
from bankpulse.user.user_model import User, UserStatus
from bankpulse.user.user_repository import UserRepository

bearer_scheme = HTTPBearer(auto_error=False)


def get_auth_db() -> Generator[Session, None, None]:
    """Keep authentication reads separate from controller-owned transactions."""
    yield from get_db()


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: Annotated[Session, Depends(get_auth_db)],
) -> User:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None:
        raise unauthorized

    try:
        payload = verify_token(token=credentials.credentials, token_type="access")
        user_id = int(payload["sub"])
        if user_id <= 0:
            raise ValueError("Invalid user ID")
    except (ValueError, TypeError, KeyError) as error:
        raise unauthorized from error

    user = UserRepository(db).get_by_id(user_id=user_id)
    if user is None:
        raise unauthorized
    if user.status != UserStatus.ACTIF:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="User is blocked."
        )
    return user


def require_roles(allowed_roles: tuple[RoleName, ...]):
    def check_role(
        user: Annotated[User, Depends(get_current_user)],
    ) -> User:
        if user.role.name not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action.",
            )
        return user

    return check_role
