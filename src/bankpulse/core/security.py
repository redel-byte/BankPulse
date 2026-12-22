from datetime import UTC, datetime, timedelta

import jwt
from jwt import ExpiredSignatureError, InvalidTokenError

from bankpulse.core.config import settings


def _secret_key() -> str:
    if not settings.jwt_secret_key:
        raise RuntimeError(
            "JWT_SECRET_KEY must be configured before using authentication"
        )
    return settings.jwt_secret_key


def create_access_token(user_id: int, login:bool=True) -> dict[str, str]:
    now = datetime.now(UTC)
    secret = _secret_key()
    refresh_payload = {
        "sub": str(user_id),
        "exp": now + timedelta(minutes=settings.refresh_token_expire_minutes),
        "type": "refresh",
    }

    if not login:
        return  jwt.encode(refresh_payload, secret, algorithm=settings.algorithm), #type: ignore

    access_payload = {
        "sub": str(user_id),
        "exp": now + timedelta(minutes=settings.access_token_expire_minutes),
        "type": "access",
    }

    return {
        "access_token": jwt.encode(
            access_payload, secret, algorithm=settings.algorithm
        ),
        "refresh_token": jwt.encode(
            refresh_payload, secret, algorithm=settings.algorithm
        ),
    }


def verify_token(token: str, token_type: str) -> dict:
    if token_type not in ("access", "refresh"):
        raise ValueError("Invalid token type")
    try:
        payload = jwt.decode(
            token,
            _secret_key(),
            algorithms=[settings.algorithm],
            options={"require": ["sub", "exp", "type"]},
        )
    except ExpiredSignatureError as error:
        raise ValueError("Token expired") from error
    except InvalidTokenError as error:
        raise ValueError("Invalid token") from error
    if payload.get("type") != token_type:
        raise ValueError("Invalid token type")
    return payload
