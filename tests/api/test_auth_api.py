import pytest

from bankpulse.core.security import create_access_token, verify_token
from bankpulse.user.user_model import User, UserStatus


def test_login_and_use_access_token(client):
    response = client.post(
        "/auth/login",
        json={
            "email": "client@example.com",
            "password": "TestPassword123!",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"access_token", "refresh_token", "token_type"}
    assert body["token_type"] == "bearer"
    assert verify_token(body["refresh_token"], "refresh")["sub"] == "3"
    profile = client.get(
        "/users/3", headers={"Authorization": f"Bearer {body['access_token']}"}
    )
    assert profile.status_code == 200
    assert profile.json()["email"] == "client@example.com"


@pytest.mark.parametrize(
    "email,password",
    [
        ("unknown@example.com", "TestPassword123!"),
        ("client@example.com", "wrong"),
    ],
)
def test_login_invalid_credentials(client, email, password):
    response = client.post("/auth/login", json={"email": email, "password": password})
    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid email or password."}
    assert response.headers["www-authenticate"] == "Bearer"


def test_login_blocked_user(client, session_factory):
    with session_factory() as db, db.begin():
        db.get(User, 3).status = UserStatus.BLOQUE

    response = client.post(
        "/auth/login",
        json={
            "email": "client@example.com",
            "password": "TestPassword123!",
        },
    )
    assert response.status_code == 403


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"email": "client@example.com"},
        {"email": "invalid", "password": "TestPassword123!"},
        {
            "email": "client@example.com",
            "password": "TestPassword123!",
            "role": "admin",
        },
    ],
)
def test_login_validates_input(client, payload):
    assert client.post("/auth/login", json=payload).status_code == 422


def test_refresh_issues_usable_access_token(client):
    token = create_access_token(3)["refresh_token"]
    response = client.post("/auth/refresh", json={"refresh_token": token})

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"access_token", "token_type"}
    assert body["token_type"] == "bearer"
    assert verify_token(body["access_token"], "access")["sub"] == "3"
    assert (
        client.get(
            "/users/3", headers={"Authorization": f"Bearer {body['access_token']}"}
        ).status_code
        == 200
    )


@pytest.mark.parametrize("kind", ["malformed", "expired", "access", "deleted"])
def test_refresh_rejects_invalid_credentials(client, expired_tokens, kind):
    tokens = {
        "malformed": "not-a-token",
        "expired": expired_tokens["refresh_token"],
        "access": create_access_token(3)["access_token"],
        "deleted": create_access_token(999)["refresh_token"],
    }
    response = client.post("/auth/refresh", json={"refresh_token": tokens[kind]})
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_refresh_rejects_user_blocked_after_login(client, session_factory):
    token = create_access_token(3)["refresh_token"]
    with session_factory() as db, db.begin():
        db.get(User, 3).status = UserStatus.BLOQUE

    response = client.post("/auth/refresh", json={"refresh_token": token})
    assert response.status_code == 403


def test_refresh_requires_token(client):
    assert client.post("/auth/refresh", json={}).status_code == 422


@pytest.mark.parametrize(
    "kind", ["missing", "malformed", "expired", "refresh", "deleted"]
)
def test_protected_route_rejects_invalid_credentials(client, expired_tokens, kind):
    tokens = {
        "malformed": "not-a-token",
        "expired": expired_tokens["access_token"],
        "refresh": create_access_token(3)["refresh_token"],
        "deleted": create_access_token(999)["access_token"],
    }
    headers = {} if kind == "missing" else {"Authorization": f"Bearer {tokens[kind]}"}
    response = client.get("/users/", headers=headers)
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_existing_access_token_rejected_after_user_is_blocked(
    client,
    auth_headers,
    session_factory,
):
    headers = auth_headers("client")
    with session_factory() as db, db.begin():
        db.get(User, 3).status = UserStatus.BLOQUE

    assert client.get("/users/3", headers=headers).status_code == 403


def test_existing_access_token_rejected_after_user_is_deleted(
    client,
    auth_headers,
    session_factory,
):
    headers = auth_headers("admin")
    with session_factory() as db, db.begin():
        db.delete(db.get(User, 1))

    assert client.get("/users/", headers=headers).status_code == 401
