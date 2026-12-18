import logging
from uuid import uuid4

from bankpulse.core.exceptions import (
    ConflictError,
    InvalidReferenceError,
    NotFoundError,
)
from bankpulse.role.role_model import RoleName
from bankpulse.user.user_model import UserStatus
from bankpulse.user.user_repository import UserRepository

from .compte_repository import CompteRepository
from .compte_schema import CompteRead, CompteStatusUpdate, CreateCompte
from .compte_service import CompteService

log = logging.getLogger(__name__)


class CompteController(CompteService):
    def __init__(self, repo: CompteRepository):
        self.repo = repo

    def list_accounts(
        self, user_id: int | None = None, offset: int = 0, limit: int = 20
    ) -> list[CompteRead]:
        accounts = self.repo.list_accounts(user_id, offset, limit)
        return [CompteRead.model_validate(account) for account in accounts]

    def get_account(self, compte_id: int) -> CompteRead:
        account = self.repo.get_by_id(compte_id)
        if account is None:
            raise NotFoundError("Account not found")
        return CompteRead.model_validate(account)

    def create_account(self, data: CreateCompte) -> CompteRead:
        with self.repo.db.begin():
            user = UserRepository(self.repo.db).get_by_id(data.iduser)
            if user is None:
                raise InvalidReferenceError("Owner does not exist")
            if user.role.name != RoleName.CLIENT:
                raise InvalidReferenceError("Account owner must be a client")
            if user.status != UserStatus.ACTIF:
                raise ConflictError("Account owner is blocked")
            account = self.repo.create(data, uuid4().hex)
            response = CompteRead.model_validate(account)
        log.info("Account created account_id=%s", response.id)
        return response

    def change_status(self, compte_id: int, data: CompteStatusUpdate) -> CompteRead:
        with self.repo.db.begin():
            account = self.repo.get_for_update(compte_id)
            if account is None:
                raise NotFoundError("Account not found")
            account = self.repo.update_status(account, data)
            response = CompteRead.model_validate(account)
        log.info("Account status changed account_id=%s", response.id)
        return response
