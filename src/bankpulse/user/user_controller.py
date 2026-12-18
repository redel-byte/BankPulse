import logging

from bankpulse.core.exceptions import (
    InvalidReferenceError,
    NotFoundError,
)
from bankpulse.core.password_utils import hash_password
from bankpulse.role.role_repository import RoleRepository
from bankpulse.user.user_schema import (
    CreateUser,
    UpdateUser,
    UserRead,
    UserStatusUpdate,
)

from .user_repository import UserRepository
from .user_service import UserService

log = logging.getLogger(__name__)


class UserController(UserService):
    def __init__(self, repo: UserRepository) -> None:
        self.repo = repo

    def create_user(self, data: CreateUser) -> UserRead:
        with self.repo.db.begin():
            if RoleRepository(self.repo.db).get_by_id(data.id_role) is None:
                raise InvalidReferenceError("Role does not exist")

            user = self.repo.create(
                data=data,
                password_hash=hash_password(data.password.get_secret_value()),
            )
            response = UserRead.model_validate(user)
        log.info("User created user_id=%s", response.id)
        return response

    def update_user(self, user_id: int, data: UpdateUser) -> UserRead:
        with self.repo.db.begin():
            user = self.repo.get_by_id(user_id)
            if user is None:
                raise NotFoundError("User not found")

            user_updated = self.repo.update(user=user, data=data)
            response = UserRead.model_validate(user_updated)
        log.info("User updated user_id=%s", response.id)
        return response

    def get_user(self, user_id: int) -> UserRead:
        user = self.repo.get_by_id(user_id=user_id)
        if user is None:
            raise NotFoundError("User not found")
        return UserRead.model_validate(user)

    def list_users(self, offset: int = 0, limit: int = 20) -> list[UserRead]:
        users = self.repo.list_users(offset=offset, limit=limit)
        return [UserRead.model_validate(user) for user in users]

    def change_status(self, user_id: int, data: UserStatusUpdate) -> UserRead:
        with self.repo.db.begin():
            user = self.repo.get_by_id(user_id)
            if user is None:
                raise NotFoundError("User not found")

            user = self.repo.update_status(user=user, data=data)
            response = UserRead.model_validate(user)
        log.info("User status changed user_id=%s", response.id)
        return response
