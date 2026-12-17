from sqlalchemy import select
from sqlalchemy.orm import Session

from .role_model import Role, RoleName
from .role_schema import RoleCreate


class RoleRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, role_id: int):
        return self.db.get(Role, role_id)

    def get_by_name(self, name: RoleName):
        return self.db.scalar(select(Role).where(Role.name == name))

    def list_roles(self):
        return list(self.db.scalars(select(Role).order_by(Role.id)).all())

    def create(self, data: RoleCreate):
        role = Role(name=data.name)
        self.db.add(role)
        self.db.flush()
        return role
