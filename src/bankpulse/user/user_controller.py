from bankpulse.user.user_schema import CreateUser, UpdateUser, UserRead, UserStatusUpdate
from bankpulse.core.password_utils import hash_password
from .user_repository import UserRepository
from .user_service import UserService



class UserController(UserService):
    def __init__(self,repo: UserRepository) -> None:
        self.repo = repo

    def create_user(self, data: CreateUser) -> UserRead:
        user = self.repo.create(data=data, password_hash=hash_password(data.password.get_secret_value()))
        return UserRead.model_validate(user)

    def update_user(self, user_id: int, data: UpdateUser) -> UserRead:
        user = self.repo.get_by_id(user_id=user_id)

        if user == None:
            return UserRead.model_validate(user)

        user_updated = self.repo.update(data=data, user=user)
        return UserRead.model_validate(user_updated)
    
    def get_user(self, user_id: int) -> UserRead:
        user = self.repo.get_by_id(user_id=user_id)
        return UserRead.model_validate(user)
    
    def list_users(self, offset: int = 0, limit: int = 20) -> list[UserRead]:
        user = self.repo.list_users(offset=offset, limit=limit)
        return [UserRead.model_validate(user)]
    
    def change_status(self, user_id: int, data: UserStatusUpdate) -> UserRead:
        user = self.repo.get_by_id(user_id)
        if user is None:
            return UserRead.model_validate(user)

        user = self.repo.update_status(data=data, user=user)
        return UserRead.model_validate(user)
