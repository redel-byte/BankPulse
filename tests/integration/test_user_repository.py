import pytest
from sqlalchemy.exc import IntegrityError

from bankpulse.core.exceptions import InvalidReferenceError
from bankpulse.user.user_controller import UserController
from bankpulse.user.user_model import User, UserStatus
from bankpulse.user.user_repository import UserRepository
from bankpulse.user.user_schema import CreateUser, UpdateUser, UserStatusUpdate


def new_user(**overrides):
    data = {
        "first_name": "New",
        "last_name": "Client",
        "email": "new@example.com",
        "password": "TestPassword123!",
        "id_role": 3,
    }
    data.update(overrides)
    return CreateUser(**data)


def test_repository_lookup_and_ordered_pagination(db):
    repo = UserRepository(db)
    assert repo.get_by_email("client@example.com").id == 3
    assert repo.get_by_email("missing@example.com") is None
    assert repo.get_by_id(999) is None
    assert [user.id for user in repo.list_users(offset=1, limit=2)] == [2, 3]


def test_create_defaults_and_commit(session_factory, seeded_users):
    with session_factory() as db:
        result = UserController(UserRepository(db)).create_user(new_user())
    with session_factory() as db:
        saved = db.get(User, result.id)
        assert saved.status == UserStatus.ACTIF
        assert saved.id_role == 3
        assert saved.email == "new@example.com"


def test_duplicate_email_constraint_rolls_back(db):
    controller = UserController(UserRepository(db))
    with pytest.raises(IntegrityError):
        controller.create_user(new_user(email="client@example.com"))
    created = controller.create_user(new_user())
    assert created.email == "new@example.com"


def test_role_foreign_key_is_enforced(db, password_hash):
    with pytest.raises(IntegrityError), db.begin():
        UserRepository(db).create(new_user(id_role=999), password_hash)


def test_controller_rejects_unknown_role_without_writing(db):
    with pytest.raises(InvalidReferenceError):
        UserController(UserRepository(db)).create_user(new_user(id_role=999))
    assert UserRepository(db).get_by_email("new@example.com") is None


def test_repository_flush_does_not_commit(session_factory, seeded_users, password_hash):
    with session_factory() as db:
        UserRepository(db).create(new_user(), password_hash)
        db.rollback()
    with session_factory() as db:
        assert UserRepository(db).get_by_email("new@example.com") is None


def test_controller_updates_and_changes_status_persist(session_factory, seeded_users):
    with session_factory() as db:
        controller = UserController(UserRepository(db))
        updated = controller.update_user(3, UpdateUser(last_name="Changed"))
        assert updated.first_name == "client"
        controller.change_status(3, UserStatusUpdate(status="bloque"))
    with session_factory() as db:
        user = db.get(User, 3)
        assert user.last_name == "Changed"
        assert user.status == UserStatus.BLOQUE


def test_controller_get_and_list(db):
    controller = UserController(UserRepository(db))
    assert controller.get_user(3).email == "client@example.com"
    assert [user.id for user in controller.list_users(2, 2)] == [3, 4]