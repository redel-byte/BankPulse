from abc import ABC, abstractmethod

from .role_schema import RoleCreate, RoleRead


class RoleService(ABC):
    @abstractmethod
    def list_roles(self) -> list[RoleRead]:
        pass

    @abstractmethod
    def get_role(self, role_id: int) -> RoleRead:
        pass

    @abstractmethod
    def create_role(self, data: RoleCreate) -> RoleRead:
        pass
