from unittest.mock import MagicMock

import pytest
from pydantic import ValidationError

from bankpulse.core.exceptions import InvalidReferenceError, NotFoundError
from bankpulse.core.password_utils import verify_password
from bankpulse.user.user_controller import UserController
from bankpulse.user.user_repository import UserRepository
from bankpulse.user.user_schema import (
    CreateUser,
    UpdateUser,
    UserRead,
    UserStatusUpdate,
)


def user_data(**overrides):
    data = {
        "first_name": "New",
        "last_name": "User",
        "email": "new@example.com",
        "password": "TestPassword123!",
        "id_role": 3,
    }
    data.update(overrides)
    return data


@pytest.mark.parametrize(
    "field,value",
    [
        ("first_name", "   "),
        ("last_name", ""),
        ("first_name", "x" * 101),
        ("email", "invalid"),
        ("password", "short"),
        ("id_role", 0),
        ("id_role", -1),
        ("unexpected", True),
    ],
)
def test_create_user_rejects_invalid_data(field, value):
    with pytest.raises(ValidationError):
        CreateUser(**user_data(**{field: value}))


def test_names_are_trimmed():
    data = CreateUser(**user_data(first_name="  New  ", last_name="  User  "))
    assert data.first_name == "New"
    assert data.last_name == "User"


@pytest.mark.parametrize("field", ["first_name", "last_name", "email"])
def test_update_rejects_explicit_null(field):
    with pytest.raises(ValidationError):
        UpdateUser(**{field: None})


@pytest.mark.parametrize(
    "field,value",
    [
        ("password", "Changed123!"),
        ("id_role", 1),
        ("status", "bloque"),
    ],
)
def test_profile_update_cannot_change_sensitive_fields(field, value):
    with pytest.raises(ValidationError):
        UpdateUser(**{field: value})


def test_partial_update_contains_only_supplied_fields():
    assert UpdateUser(first_name="New").model_dump(exclude_unset=True) == {
        "first_name": "New"
    }
    assert UpdateUser().model_dump(exclude_unset=True) == {}


def test_invalid_status_rejected():
    with pytest.raises(ValidationError):
        UserStatusUpdate(status="unknown")


def test_read_schema_excludes_password(user_factory):
    result = UserRead.model_validate(user_factory()).model_dump()
    assert "password" not in result
    assert "password_hash" not in result


@pytest.fixture
def repo():
    repository = MagicMock(spec=UserRepository)
    repository.db = MagicMock()
    return repository


def test_create_hashes_password_before_saving(repo, user_factory):
    repo.create.return_value = user_factory()
    result = UserController(repo).create_user(CreateUser(**user_data()))

    saved_hash = repo.create.call_args.kwargs["password_hash"]
    assert saved_hash != "TestPassword123!"
    assert verify_password("TestPassword123!", saved_hash)
    assert result.id == 1


def test_create_with_unknown_role_does_not_save(repo):
    repo.db.get.return_value = None

    with pytest.raises(InvalidReferenceError):
        UserController(repo).create_user(CreateUser(**user_data()))

    repo.create.assert_not_called()


@pytest.mark.parametrize("operation", ["get", "update", "status"])
def test_missing_user_raises_not_found(repo, operation):
    repo.get_by_id.return_value = None
    controller = UserController(repo)

    with pytest.raises(NotFoundError):
        if operation == "get":
            controller.get_user(99)
        elif operation == "update":
            controller.update_user(99, UpdateUser(first_name="Changed"))
        else:
            controller.change_status(99, UserStatusUpdate(status="bloque"))

    repo.update.assert_not_called()
    repo.update_status.assert_not_called()