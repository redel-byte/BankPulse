import pytest
from sqlalchemy import select

from bankpulse.core.password_utils import verify_password
from bankpulse.user.user_model import User, UserStatus


def payload(**overrides):
    data = {
        "first_name": "New",
        "last_name": "Client",
        "email": "new@example.com",
        "password": "TestPassword123!",
        "id_role": 3,
    }
    data.update(overrides)
    return data


@pytest.mark.parametrize(
    "actor,role_id",
    [
        ("admin", 3),
        ("admin", 2),
        ("manager", 3),
    ],
)
def test_create_user_persists_hash_and_hides_secrets(
    client, auth_headers, session_factory, actor, role_id
):
    response = client.post(
        "/users/", json=payload(id_role=role_id), headers=auth_headers(actor)
    )
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "new@example.com"
    assert body["status"] == "actif"
    assert body["id_role"] == role_id
    assert "password" not in body
    assert "password_hash" not in body
    with session_factory() as db:
        saved = db.get(User, body["id"])
        assert saved is not None
        assert saved.password_hash != payload()["password"]
        assert verify_password(payload()["password"], saved.password_hash)


@pytest.mark.parametrize(
    "actor,role_id", [("client", 3), ("manager", 1), ("manager", 2)]
)
def test_creation_permissions(client, auth_headers, actor, role_id):
    response = client.post(
        "/users/", json=payload(id_role=role_id), headers=auth_headers(actor)
    )
    assert response.status_code == 403


def test_creation_requires_authentication(client):
    assert client.post("/users/", json=payload()).status_code == 401


def test_create_duplicate_email_does_not_add_user(
    client, auth_headers, session_factory
):
    response = client.post(
        "/users/", json=payload(email="client@example.com"), headers=auth_headers()
    )
    assert response.status_code == 409
    with session_factory() as db:
        users = list(db.scalars(select(User)).all())
        assert len(users) == 5
        assert db.get(User, 3).first_name == "client"


def test_create_unknown_role(client, auth_headers):
    response = client.post("/users/", json=payload(id_role=999), headers=auth_headers())
    assert response.status_code == 400


@pytest.mark.parametrize(
    "changes",
    [
        {"email": "invalid"},
        {"password": "short"},
        {"first_name": " "},
        {"last_name": "x" * 101},
        {"id_role": 0},
        {"status": "actif"},
    ],
)
def test_create_validates_input(client, auth_headers, changes):
    response = client.post("/users/", json=payload(**changes), headers=auth_headers())
    assert response.status_code == 422


@pytest.mark.parametrize(
    "actor,expected_ids",
    [
        ("admin", [1, 2, 3, 4, 5]),
        ("manager", [3]),
        ("other_manager", [4]),
        ("client", [3]),
    ],
)
def test_list_users_respects_scope(client, auth_headers, actor, expected_ids):
    response = client.get("/users/", headers=auth_headers(actor))
    assert response.status_code == 200
    assert [user["id"] for user in response.json()] == expected_ids
    for user in response.json():
        assert "password" not in user
        assert "password_hash" not in user


def test_list_pagination(client, auth_headers):
    response = client.get("/users/?offset=1&limit=2", headers=auth_headers())
    assert response.status_code == 200
    assert [user["id"] for user in response.json()] == [2, 3]


@pytest.mark.parametrize("query", ["offset=-1", "limit=0", "limit=101"])
def test_invalid_pagination(client, auth_headers, query):
    assert client.get(f"/users/?{query}", headers=auth_headers()).status_code == 422


@pytest.mark.parametrize(
    "actor,user_id,expected",
    [
        ("admin", 4, 200),
        ("manager", 3, 200),
        ("client", 3, 200),
        ("manager", 4, 404),
        ("client", 4, 404),
        ("admin", 999, 404),
    ],
)
def test_get_user_permissions(client, auth_headers, actor, user_id, expected):
    response = client.get(f"/users/{user_id}", headers=auth_headers(actor))
    assert response.status_code == expected
    if expected == 200:
        assert response.json()["id"] == user_id
        assert "password_hash" not in response.json()


def test_manager_updates_assigned_client(client, auth_headers, session_factory):
    response = client.patch(
        "/users/3", json={"first_name": "Updated"}, headers=auth_headers("manager")
    )
    assert response.status_code == 200
    assert response.json()["first_name"] == "Updated"
    assert response.json()["email"] == "client@example.com"
    with session_factory() as db:
        assert db.get(User, 3).first_name == "Updated"


@pytest.mark.parametrize(
    "actor,user_id,expected",
    [
        ("client", 3, 403),
        ("admin", 3, 403),
        ("manager", 4, 404),
        ("manager", 999, 404),
    ],
)
def test_update_permissions(client, auth_headers, actor, user_id, expected):
    response = client.patch(
        f"/users/{user_id}", json={"first_name": "Updated"}, headers=auth_headers(actor)
    )
    assert response.status_code == expected


def test_update_duplicate_email_rolls_back_other_changes(
    client, auth_headers, session_factory
):
    response = client.patch(
        "/users/3",
        json={
            "first_name": "Must not persist",
            "email": "other@example.com",
        },
        headers=auth_headers("manager"),
    )
    assert response.status_code == 409
    with session_factory() as db:
        saved = db.get(User, 3)
        assert saved.email == "client@example.com"
        assert saved.first_name == "client"


@pytest.mark.parametrize(
    "data",
    [
        {"email": None},
        {"email": "invalid"},
        {"first_name": " "},
        {"id_role": 1},
        {"password": "Replacement123!"},
        {"status": "bloque"},
    ],
)
def test_update_validates_input(client, auth_headers, data):
    response = client.patch("/users/3", json=data, headers=auth_headers("manager"))
    assert response.status_code == 422


def test_admin_blocks_and_unblocks_user(client, auth_headers, session_factory):
    for status in ["bloque", "actif"]:
        response = client.patch(
            "/users/3/status", json={"status": status}, headers=auth_headers()
        )
        assert response.status_code == 200
        assert response.json()["status"] == status
        with session_factory() as db:
            assert db.get(User, 3).status == UserStatus(status)


@pytest.mark.parametrize("actor", ["client", "manager"])
def test_status_change_requires_admin(client, auth_headers, actor):
    response = client.patch(
        "/users/3/status", json={"status": "bloque"}, headers=auth_headers(actor)
    )
    assert response.status_code == 403


def test_status_change_missing_user(client, auth_headers):
    response = client.patch(
        "/users/999/status", json={"status": "bloque"}, headers=auth_headers()
    )
    assert response.status_code == 404


def test_status_change_invalid_status(client, auth_headers):
    response = client.patch(
        "/users/3/status", json={"status": "unknown"}, headers=auth_headers()
    )
    assert response.status_code == 422
