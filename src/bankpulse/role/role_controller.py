import logging

from bankpulse.core.exceptions import NotFoundError

from .role_repository import RoleRepository
from .role_schema import RoleCreate, RoleRead
from .role_service import RoleService

log = logging.getLogger(__name__)


class RoleController(RoleService):
    def __init__(self, repo: RoleRepository):
        self.repo = repo

    def list_roles(self) -> list[RoleRead]:
        return [RoleRead.model_validate(role) for role in self.repo.list_roles()]

    def get_role(self, role_id: int) -> RoleRead:
        role = self.repo.get_by_id(role_id)
        if role is None:
            raise NotFoundError("Role not found")
        return RoleRead.model_validate(role)

    def create_role(self, data: RoleCreate) -> RoleRead:
        with self.repo.db.begin():
            role = self.repo.create(data)
            response = RoleRead.model_validate(role)
        log.info("Role created role_id=%s", response.id)
        return response
