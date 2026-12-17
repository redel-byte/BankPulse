"""Validate request boundaries and prevent credentials leaking into responses."""

import os

import pytest
from pydantic import ValidationError

os.environ.setdefault(
    "DATABASE_URL", "postgresql+psycopg://unused:unused@localhost/unused"
)

from bankpulse import User
from bankpulse.role.role_model import RoleName
from bankpulse.role.role_schema import RoleCreate, RoleRead
from bankpulse.user.user_model import UserStatus
from bankpulse.user.user_schema import (
    CreateUser,
    UpdateUser,
    UserRead,
    UserStatusUpdate,
)


def user_input(**overrides):
    return {
        "first_name": "  Sara  ",
        "last_name": "Amrani",
        "email": "sara@example.com",
        "password": "example-password",
        "id_role": 1,
    } | overrides


def test_create_user_validates_names_and_masks_password():
    user = CreateUser(**user_input())
    assert user.first_name == "Sara"
    assert user.password.get_secret_value() == "example-password"
    assert "example-password" not in repr(user)
    assert "example-password" not in user.model_dump_json()


@pytest.mark.parametrize(
    "overrides",
    [
        {"first_name": "   "},
        {"last_name": "x" * 101},
        {"email": "invalid-email"},
        {"password": "short"},
        {"id_role": 0},
        {"id": 1},
        {"status": "bloque"},
        {"password_hash": "should-not-be-accepted"},
    ],
)
def test_create_user_rejects_invalid_or_unexpected_fields(overrides):
    with pytest.raises(ValidationError):
        CreateUser(**user_input(**overrides))


def test_user_response_from_orm_excludes_credentials():
    record = User(
        id=1,
        first_name="Sara",
        last_name="Amrani",
        email="sara@example.com",
        password_hash="stored-secret-hash",
        status=UserStatus.ACTIF,
        id_role=1,
    )
    response = UserRead.model_validate(record).model_dump(mode="json")
    assert response == {
        "id": 1,
        "first_name": "Sara",
        "last_name": "Amrani",
        "email": "sara@example.com",
        "status": "actif",
        "id_role": 1,
    }


def test_profile_update_contains_only_supplied_fields():
    update = UpdateUser(first_name="  Nadia  ")
    assert update.model_dump(exclude_unset=True) == {"first_name": "Nadia"}
    assert UpdateUser().model_dump(exclude_unset=True) == {}


@pytest.mark.parametrize("field", ["first_name", "last_name", "email"])
def test_profile_update_rejects_explicit_null(field):
    with pytest.raises(ValidationError):
        UpdateUser(**{field: None})


@pytest.mark.parametrize(
    "values",
    [
        {"id_role": 2},
        {"status": "bloque"},
        {"password": "another-password"},
    ],
)
def test_profile_update_cannot_change_protected_fields(values):
    with pytest.raises(ValidationError):
        UpdateUser(**values)


def test_status_update_uses_existing_enum():
    assert UserStatusUpdate(status="bloque").status is UserStatus.BLOQUE
    with pytest.raises(ValidationError):
        UserStatusUpdate(status="unknown")


def test_roles_use_existing_enum():
    assert RoleCreate(name="gestionnaire").name is RoleName.GESTIONNAIRE
    assert RoleRead(id=1, name="client").name is RoleName.CLIENT
    with pytest.raises(ValidationError):
        RoleCreate(name="unknown")


def test_user_names_accept_database_lengths():
    user = CreateUser(**user_input(first_name="Li", last_name="x" * 100))
    assert user.first_name == "Li"
    assert len(user.last_name) == 100


@pytest.mark.parametrize("values", [{"first_name": "   "}, {"email": "invalid"}])
def test_profile_update_validates_supplied_values(values):
    with pytest.raises(ValidationError):
        UpdateUser(**values)


@pytest.mark.parametrize("values", [{"id": 0}, {"id_role": -1}])
def test_user_response_requires_positive_identifiers(values):
    data = {
        "id": 1,
        "first_name": "Sara",
        "last_name": "Amrani",
        "email": "sara@example.com",
        "status": "actif",
        "id_role": 1,
    } | values
    with pytest.raises(ValidationError):
        UserRead(**data)
