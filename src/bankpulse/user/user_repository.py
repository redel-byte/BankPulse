from sqlalchemy import select
from sqlalchemy.orm import Session

from .user_model import User
from .user_schema import CreateUser, UpdateUser, UserStatusUpdate


class UserRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, user_id: int):
        return self.db.get(User, user_id)

    def get_for_update(self, user_id: int):
        statement = select(User).where(User.id == user_id).with_for_update()
        return self.db.scalar(statement)

    def get_by_email(self, email: str):
        return self.db.scalar(select(User).where(User.email == email))

    def list_users(self, offset: int = 0, limit: int = 20):
        statement = select(User).order_by(User.id).offset(offset).limit(limit)
        return list(self.db.scalars(statement).all())

    def create(self, data: CreateUser, password_hash: str):
        user = User(
            first_name=data.first_name,
            last_name=data.last_name,
            email=str(data.email),
            id_role=data.id_role,
            password_hash=password_hash,
        )
        self.db.add(user)
        self.db.flush()
        return user

    def update(self, user: User, data: UpdateUser):
        if data.first_name is not None:
            user.first_name = data.first_name
        if data.last_name is not None:
            user.last_name = data.last_name
        if data.email is not None:
            user.email = str(data.email)
        self.db.flush()
        return user

    def update_status(self, user: User, data: UserStatusUpdate):
        user.status = data.status
        self.db.flush()
        return user
