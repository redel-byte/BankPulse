from abc import ABC, abstractmethod

from .user_schema import (
    CreateUser,
    UpdateUser,
    UserRead,
    UserStatusUpdate,
)


class UserService(ABC):
    @abstractmethod
    def create_user(self, data: CreateUser) -> UserRead:
        pass

    @abstractmethod
    def get_user(self, user_id: int) -> UserRead:
        pass

    @abstractmethod
    def list_users(
        self, offset: int = 0, limit: int = 20
    ) -> list[UserRead]:
        pass

    @abstractmethod
    def update_user(
        self, user_id: int, data: UpdateUser
    ) -> UserRead:
        pass

    @abstractmethod
    def change_status(
        self, user_id: int, data: UserStatusUpdate
    ) -> UserRead:
        pass