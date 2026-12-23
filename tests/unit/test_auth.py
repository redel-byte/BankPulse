
import pytest
from fastapi import HTTPException

from bankpulse.auth.auth_controller import Auth
from bankpulse.auth.auth_schema import LoginSchema, RefreshTokenRequist
from bankpulse.core.security import create_access_token, verify_token
from bankpulse.user.user_model import UserStatus
from tests.fakes.fake_user_repository import FakeUserRepository


def test_login_returns_tokens_for_active_user(user_factory):
    user = user_factory()
    auth = Auth(FakeUserRepository([user]))

    result = auth.login(LoginSchema(email=user.email, password="TestPassword123!"))

    assert result.token_type == "bearer"
    assert verify_token(result.access_token, "access")["sub"] == str(user.id)
    assert verify_token(result.refresh_token, "refresh")["sub"] == str(user.id)


@pytest.mark.parametrize(
    "email,password",
    [
        ("unknown@example.com", "TestPassword123!"),
        ("client@example.com", "WrongPassword123!"),
    ],
)
def test_login_rejects_invalid_credentials(user_factory, email, password):
    auth = Auth(FakeUserRepository([user_factory()]))

    with pytest.raises(HTTPException) as caught:
        auth.login(LoginSchema(email=email, password=password))

    assert caught.value.status_code == 401
    assert caught.value.detail == "Invalid email or password."
    assert caught.value.headers == {"WWW-Authenticate": "Bearer"}


def test_login_rejects_blocked_user(user_factory):
    user = user_factory(status=UserStatus.BLOQUE)

    with pytest.raises(HTTPException) as caught:
        Auth(FakeUserRepository([user])).login(
            LoginSchema(email=user.email, password="TestPassword123!")
        )

    assert caught.value.status_code == 403


def test_refresh_returns_access_token_for_same_user(user_factory):
    user = user_factory()
    token = create_access_token(user.id)["refresh_token"]

    result = Auth(FakeUserRepository([user])).GenerateRefreshToken(
        RefreshTokenRequist(refresh_token=token)
    )

    assert verify_token(result.access_token, "access")["sub"] == str(user.id)
    assert result.token_type == "bearer"
    assert "refresh_token" not in result.model_dump()


@pytest.mark.parametrize("status,expected", [(UserStatus.BLOQUE, 403), (None, 401)])
def test_refresh_rechecks_user_exists_and_is_active(user_factory, status, expected):
    users = [] if status is None else [user_factory(status=status)]
    token = create_access_token(1)["refresh_token"]

    with pytest.raises(HTTPException) as caught:
        Auth(FakeUserRepository(users)).GenerateRefreshToken(
            RefreshTokenRequist(refresh_token=token)
        )

    assert caught.value.status_code == expected
