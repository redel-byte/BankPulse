"""Exercise the real user routes with a temporary database."""

import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session

os.environ.setdefault(
    "DATABASE_URL", "postgresql+psycopg://unused:unused@localhost/unused"
)

from bankpulse.core.database import Base, get_db
from bankpulse.core.exceptions import NotFoundError
from bankpulse.core.password_utils import verify_password
from bankpulse.main import app
from bankpulse.role.role_model import Role, RoleName
from bankpulse.user.user_controller import UserController
from bankpulse.user.user_model import User
from bankpulse.user.user_repository import UserRepository
from bankpulse.user.user_schema import UserStatusUpdate


@pytest.fixture
def api(tmp_path):
    engine = create_engine(
        "sqlite+pysqlite:///" + (tmp_path / "users.db").as_posix(),
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    with Session(engine) as db:
        role = Role(name=RoleName.GESTIONNAIRE)
        db.add(role)
        db.commit()
        role_id = role.id

    def test_db():
        with Session(engine) as db:
            yield db

    app.dependency_overrides[get_db] = test_db
    try:
        with TestClient(app) as client:
            yield client, engine, role_id
    finally:
        app.dependency_overrides.pop(get_db, None)
        engine.dispose()


def payload(role_id, email="sara@example.com"):
    return {
        "first_name": "Sara",
        "last_name": "Amrani",
        "email": email,
        "password": "example-password",
        "id_role": role_id,
    }


def test_create_is_registered_persisted_and_excludes_credentials(api):
    client, engine, role_id = api
    response = client.post("/users/", json=payload(role_id))
    assert response.status_code == 201
    data = response.json()
    assert data["first_name"] == "Sara"
    assert "password" not in data
    assert "password_hash" not in data
    with Session(engine) as db:
        user = db.get(User, data["id"])
        assert user is not None
        assert verify_password("example-password", user.password_hash)


def test_patch_reads_json_and_commits_only_supplied_fields(api):
    client, engine, role_id = api
    user_id = client.post("/users/", json=payload(role_id)).json()["id"]
    response = client.patch(f"/users/{user_id}", json={"first_name": "Nadia"})
    assert response.status_code == 200
    assert response.json()["last_name"] == "Amrani"
    with Session(engine) as db:
        assert db.get(User, user_id).first_name == "Nadia"


def test_missing_user_returns_404(api):
    client, _, _ = api
    response = client.patch("/users/9999", json={"first_name": "Nadia"})
    assert response.status_code == 404
    assert response.json()["detail"] == "User not found"


def test_create_duplicate_email_returns_conflict_and_rolls_back(api):
    client, engine, role_id = api
    assert client.post("/users/", json=payload(role_id)).status_code == 201
    assert client.post("/users/", json=payload(role_id)).status_code == 409
    with Session(engine) as db:
        assert len(db.scalars(select(User)).all()) == 1
    assert (
        client.post("/users/", json=payload(role_id, "another@example.com")).status_code
        == 201
    )


def test_invalid_role_returns_400_without_saving_user(api):
    client, engine, _ = api
    response = client.post("/users/", json=payload(9999))
    assert response.status_code == 400
    with Session(engine) as db:
        assert db.scalars(select(User)).all() == []


def test_patch_duplicate_email_does_not_save_other_changes(api):
    client, engine, role_id = api
    client.post("/users/", json=payload(role_id))
    other = client.post("/users/", json=payload(role_id, "other@example.com")).json()
    response = client.patch(
        f"/users/{other['id']}",
        json={
            "first_name": "Changed",
            "email": "sara@example.com",
        },
    )
    assert response.status_code == 409
    with Session(engine) as db:
        user = db.get(User, other["id"])
        assert user.first_name == "Sara"
        assert user.email == "other@example.com"


def test_patch_accepts_unchanged_email(api):
    client, _, role_id = api
    user = client.post("/users/", json=payload(role_id)).json()
    response = client.patch(f"/users/{user['id']}", json={"email": user["email"]})
    assert response.status_code == 200


@pytest.mark.parametrize(
    "data", [{"email": "bad"}, {"first_name": None}, {"status": "bloque"}]
)
def test_patch_invalid_body_returns_422(api, data):
    client, _, _ = api
    assert client.patch("/users/9999", json=data).status_code == 422


def test_database_unique_constraint_returns_409(api, monkeypatch):
    client, engine, role_id = api
    client.post("/users/", json=payload(role_id))
    # Simulate the duplicate precheck missing a concurrent insertion.
    monkeypatch.setattr(UserRepository, "get_by_email", lambda self, email: None)
    response = client.post("/users/", json=payload(role_id))
    assert response.status_code == 409
    assert "INSERT" not in response.text
    with Session(engine) as db:
        assert len(db.scalars(select(User)).all()) == 1


def test_controller_list_get_and_status_change(api):
    client, engine, role_id = api
    user_id = client.post("/users/", json=payload(role_id)).json()["id"]
    with Session(engine) as db:
        controller = UserController(UserRepository(db))
        assert controller.get_user(user_id).id == user_id
        assert [user.id for user in controller.list_users()] == [user_id]
        assert controller.list_users(offset=1) == []
        with pytest.raises(NotFoundError):
            controller.get_user(9999)

    with Session(engine) as db:
        controller = UserController(UserRepository(db))
        assert (
            controller.change_status(
                user_id, UserStatusUpdate(status="bloque")
            ).status.value
            == "bloque"
        )
    with Session(engine) as db:
        assert db.get(User, user_id).status.value == "bloque"
    with Session(engine) as db:
        controller = UserController(UserRepository(db))
        with pytest.raises(NotFoundError):
            controller.change_status(9999, UserStatusUpdate(status="bloque"))


def test_get_user_returns_public_data_or_404(api):
    client, _, role_id = api
    user = client.post("/users/", json=payload(role_id)).json()
    response = client.get(f"/users/{user['id']}")
    assert response.status_code == 200
    assert response.json() == user
    assert client.get("/users/9999").status_code == 404


def test_list_users_supports_pagination(api):
    client, _, role_id = api
    assert client.get("/users/").json() == []
    first = client.post("/users/", json=payload(role_id)).json()
    second = client.post("/users/", json=payload(role_id, "second@example.com")).json()
    response = client.get("/users/")
    assert response.status_code == 200
    assert response.json() == [first, second]
    assert client.get("/users/?offset=1&limit=1").json() == [second]
    assert client.get("/users/?offset=2").json() == []


@pytest.mark.parametrize("query", ["offset=-1", "limit=0", "limit=101"])
def test_list_rejects_invalid_pagination(api, query):
    client, _, _ = api
    assert client.get("/users/?" + query).status_code == 422


def test_change_status_route_persists_block_and_unblock(api):
    client, engine, role_id = api
    user_id = client.post("/users/", json=payload(role_id)).json()["id"]
    for status in ("bloque", "actif"):
        response = client.patch(f"/users/{user_id}/status", json={"status": status})
        assert response.status_code == 200
        assert response.json()["status"] == status
        assert "password_hash" not in response.json()
        with Session(engine) as db:
            assert db.get(User, user_id).status.value == status


def test_change_status_route_handles_missing_user_and_invalid_input(api):
    client, _, _ = api
    assert (
        client.patch("/users/9999/status", json={"status": "bloque"}).status_code == 404
    )
    assert (
        client.patch("/users/9999/status", json={"status": "unknown"}).status_code
        == 422
    )
