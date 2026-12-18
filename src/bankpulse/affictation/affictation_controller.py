import logging

from bankpulse.core.exceptions import (
    ConflictError,
    InvalidReferenceError,
    NotFoundError,
)
from bankpulse.role.role_model import RoleName
from bankpulse.user.user_model import UserStatus
from bankpulse.user.user_repository import UserRepository

from .affictation_repository import AffectationRepository
from .affictation_schema import AffectationRead, CreateAffectation, UpdateAffectation
from .affictation_service import AffectationService

log = logging.getLogger(__name__)


class AffectationController(AffectationService):
    def __init__(self, repo: AffectationRepository):
        self.repo = repo
        self.users = UserRepository(repo.db)

    def check_manager(self, manager_id: int):
        manager = self.users.get_by_id(manager_id)
        if manager is None:
            raise InvalidReferenceError("Manager does not exist")
        if manager.role.name != RoleName.GESTIONNAIRE:
            raise InvalidReferenceError("User must have the gestionnaire role")
        if manager.status != UserStatus.ACTIF:
            raise ConflictError("Manager is blocked")

    def list_affectations(
        self, offset: int = 0, limit: int = 20
    ) -> list[AffectationRead]:
        records = self.repo.list_affectations(offset, limit)
        return [AffectationRead.model_validate(record) for record in records]

    def get_affectation(self, affectation_id: int) -> AffectationRead:
        record = self.repo.get_by_id(affectation_id)
        if record is None:
            raise NotFoundError("Assignment not found")
        return AffectationRead.model_validate(record)

    def create_affectation(self, data: CreateAffectation) -> AffectationRead:
        with self.repo.db.begin():
            client = self.users.get_by_id(data.id_client)
            if client is None:
                raise InvalidReferenceError("Client does not exist")
            if client.role.name != RoleName.CLIENT:
                raise InvalidReferenceError("User must have the client role")
            self.check_manager(data.idgestionnaire)
            record = self.repo.create(data)
            response = AffectationRead.model_validate(record)
        log.info("Assignment created assignment_id=%s", response.id)
        return response

    def update_affectation(
        self, affectation_id: int, data: UpdateAffectation
    ) -> AffectationRead:
        with self.repo.db.begin():
            record = self.repo.get_by_id(affectation_id)
            if record is None:
                raise NotFoundError("Assignment not found")
            self.check_manager(data.idgestionnaire)
            record = self.repo.update(record, data)
            response = AffectationRead.model_validate(record)
        log.info("Assignment updated assignment_id=%s", response.id)
        return response
