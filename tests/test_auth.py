from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from bankpulse.auth import auth_router
from bankpulse.core.config import settings
from bankpulse.core.database import get_db
from bankpulse.core.password_utils import hash_password
from bankpulse.core.security import create_access_token, verify_token
from bankpulse.main import app
from bankpulse.user.user_model import UserStatus


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(
        settings, "jwt_secret_key", "test-only-secret-key-at-least-32-bytes-long"
    )
    monkeypatch.setattr(settings, "access_token_expire_minutes", 30)
    monkeypatch.setattr(settings, "refresh_token_expire_minutes", 10080)
    user = SimpleNamespace(
        id=7, password_hash=hash_password("correct password"), status=UserStatus.ACTIF
    )

    class Repository:
        def __init__(self, db):
            pass

        def get_by_email(self, email):
            return user if email == "user@example.com" else None

        def get_by_id(self, user_id):
            return user if user_id == user.id else None

    monkeypatch.setattr(auth_router, "UserRepository", Repository)
    app.dependency_overrides[get_db] = lambda: None
    try:
        with TestClient(app) as test_client:
            yield test_client, user
    finally:
        app.dependency_overrides.pop(get_db, None)


def test_login_returns_valid_token_pair(client):
    http, _ = client
    response = http.post(
        "/auth/login",
        json={"email": "user@example.com", "password": "correct password"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["token_type"] == "bearer"
    access = verify_token(data["access_token"], "access")
    refresh = verify_token(data["refresh_token"], "refresh")
    assert access["sub"] == refresh["sub"] == "7"
    assert refresh["exp"] > access["exp"]


@pytest.mark.parametrize(
    "email,password",
    [
        ("user@example.com", "wrong password"),
        ("missing@example.com", "correct password"),
    ],
)
def test_invalid_credentials(client, email, password):
    http, _ = client
    response = http.post("/auth/login", json={"email": email, "password": password})
    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid email or password."}


def test_blocked_user(client):
    http, user = client
    user.status = UserStatus.BLOQUE
    response = http.post(
        "/auth/login",
        json={"email": "user@example.com", "password": "correct password"},
    )
    assert response.status_code == 403


def test_invalid_email(client):
    http, _ = client
    assert (
        http.post(
            "/auth/login", json={"email": "invalid", "password": "password"}
        ).status_code
        == 422
    )


def test_token_types_are_distinct(client):
    tokens = create_access_token(7)
    with pytest.raises(ValueError, match="Invalid token type"):
        verify_token(tokens["refresh_token"], "access")
    with pytest.raises(ValueError, match="Invalid token type"):
        verify_token(tokens["access_token"], "refresh")


def test_expired_token(client, monkeypatch):
    monkeypatch.setattr(settings, "access_token_expire_minutes", -1)
    token = create_access_token(7)["access_token"]
    with pytest.raises(ValueError, match="Token expired"):
        verify_token(token, "access")


def test_refresh_returns_valid_access_token(client):
    http, _ = client
    login = http.post(
        "/auth/login",
        json={"email": "user@example.com", "password": "correct password"},
    )
    assert login.status_code == 200
    response = http.post(
        "/auth/refresh", json={"refresh_token": login.json()["refresh_token"]}
    )
    assert response.status_code == 200
    data = response.json()
    assert set(data) == {"access_token", "token_type"}
    assert data["token_type"] == "bearer"
    access = verify_token(data["access_token"], "access")
    assert access["sub"] == "7"
    refresh = verify_token(login.json()["refresh_token"], "refresh")
    assert access["exp"] < refresh["exp"]


def test_refresh_rejects_invalid_token(client):
    http, _ = client
    response = http.post("/auth/refresh", json={"refresh_token": "invalid"})
    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid or expired refresh token."}
    assert response.headers["www-authenticate"] == "Bearer"


def test_refresh_rejects_expired_token(client, monkeypatch):
    http, _ = client
    monkeypatch.setattr(settings, "refresh_token_expire_minutes", -1)
    token = create_access_token(7)["refresh_token"]
    response = http.post("/auth/refresh", json={"refresh_token": token})
    assert response.status_code == 401


@pytest.mark.parametrize("token_type", [None, "access"])
def test_refresh_rejects_access_token(client, token_type):
    http, _ = client
    body = {"refresh_token": create_access_token(7)["access_token"]}
    if token_type is not None:
        body["token_type"] = token_type
    response = http.post("/auth/refresh", json=body)
    assert response.status_code == 401


def test_refresh_rejects_user_blocked_after_login(client):
    http, user = client
    token = create_access_token(user.id)["refresh_token"]
    user.status = UserStatus.BLOQUE
    response = http.post("/auth/refresh", json={"refresh_token": token})
    assert response.status_code == 403
    assert response.json() == {"detail": "User is blocked."}


def test_refresh_rejects_missing_user(client):
    http, _ = client
    token = create_access_token(999)["refresh_token"]
    response = http.post("/auth/refresh", json={"refresh_token": token})
    assert response.status_code == 401


@pytest.mark.parametrize("body", [{}, {"refresh_token": None}])
def test_refresh_requires_token(client, body):
    http, _ = client
    assert http.post("/auth/refresh", json=body).status_code == 422
