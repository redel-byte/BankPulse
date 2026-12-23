from tempfile import TemporaryDirectory

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

_environment = pytest.MonkeyPatch()
_log_directory = TemporaryDirectory(prefix="bankpulse-tests-")
_environment.setenv("DATABASE_URL", "sqlite://")
_environment.setenv(
    "JWT_SECRET_KEY", "bankpulse-test-secret-only-32-characters-minimum"
)
_environment.setenv("LOG_DIR", _log_directory.name)

from bankpulse.affictation.affictation_model import Affectation
from bankpulse.core.database import Base, get_db
from bankpulse.core.password_utils import hash_password
from bankpulse.core.rbac import get_auth_db
from bankpulse.core.security import create_access_token
from bankpulse.main import app
from bankpulse.role.role_model import Role, RoleName
from bankpulse.user.user_model import User, UserStatus

TEST_PASSWORD = "TestPassword123!"


@pytest.fixture(scope="session", autouse=True)
def restore_test_environment():
    yield
    import logging

    root = logging.getLogger()
    for handler in root.handlers[:]:
        if getattr(handler, "baseFilename", "").startswith(_log_directory.name):
            handler.close()
            root.removeHandler(handler)
    _environment.undo()
    _log_directory.cleanup()


@pytest.fixture(scope="session")
def password_hash():
    return hash_password(TEST_PASSWORD)


@pytest.fixture
def user_factory(password_hash):

    def make_user(**overrides):
        values = {
            "id": 1,
            "first_name": "Test",
            "last_name": "User",
            "email": "client@example.com",
            "password_hash": password_hash,
            "status": UserStatus.ACTIF,
            "id_role": 3,
        }
        values.update(overrides)
        return User(**values)

    return make_user


@pytest.fixture
def session_factory():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    try:
        yield sessionmaker(bind=engine, expire_on_commit=False)
    finally:
        engine.dispose()


@pytest.fixture
def seeded_users(session_factory, password_hash):
    with session_factory() as db, db.begin():
        db.add_all(
            [
                Role(id=1, name=RoleName.ADMIN),
                Role(id=2, name=RoleName.GESTIONNAIRE),
                Role(id=3, name=RoleName.CLIENT),
            ]
        )
        db.flush()
        users = {}
        for user_id, name, role_id in [
            (1, "admin", 1),
            (2, "manager", 2),
            (3, "client", 3),
            (4, "other", 3),
            (5, "other_manager", 2),
        ]:
            user = User(
                id=user_id,
                first_name=name,
                last_name="Test",
                email=f"{name}@example.com",
                password_hash=password_hash,
                status=UserStatus.ACTIF,
                id_role=role_id,
            )
            db.add(user)
            users[name] = user
        db.flush()
        db.add_all(
            [
                Affectation(id_client=3, idgestionnaire=2),
                Affectation(id_client=4, idgestionnaire=5),
            ]
        )
    return users


@pytest.fixture
def db(session_factory, seeded_users):
    with session_factory() as session:
        yield session


@pytest.fixture
def client(session_factory, seeded_users):
    def override_db():
        with session_factory() as session:
            yield session

    previous = app.dependency_overrides.copy()
    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_auth_db] = override_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous)


@pytest.fixture
def auth_headers(seeded_users):
    def headers(name="admin"):
        token = create_access_token(seeded_users[name].id)["access_token"]
        return {"Authorization": f"Bearer {token}"}

    return headers


@pytest.fixture
def expired_tokens(monkeypatch):
    from bankpulse.core.config import settings

    with monkeypatch.context() as patch:
        patch.setattr(settings, "access_token_expire_minutes", -1)
        patch.setattr(settings, "refresh_token_expire_minutes", -1)
        return create_access_token(1)
