import logging
from decimal import Decimal

from bankpulse.compte.compte_model import StatutCompte
from bankpulse.compte.compte_repository import CompteRepository
from bankpulse.core.exceptions import ConflictError, NotFoundError
from bankpulse.transaction.transaction_model import Type
from bankpulse.transaction.transaction_repository import TransactionRepository
from bankpulse.user.user_model import UserStatus
from bankpulse.user.user_repository import UserRepository

from .virement_repository import VirementRepository
from .virement_schema import CreateVirement, VirementRead
from .virement_service import VirementService

log = logging.getLogger(__name__)


class VirementController(VirementService):
    def __init__(self, repo: VirementRepository):
        self.repo = repo
        self.accounts = CompteRepository(repo.db)
        self.users = UserRepository(repo.db)
        self.transactions = TransactionRepository(repo.db)

    def transfer(self, data: CreateVirement) -> VirementRead:
        with self.repo.db.begin():
            # Always lock in account ID order, including transfers in reverse.
            first_id = min(data.idcomptesource, data.idcompte_destination)
            second_id = max(data.idcomptesource, data.idcompte_destination)
            first = self.accounts.get_for_update(first_id)
            second = self.accounts.get_for_update(second_id)
            if first is None or second is None:
                raise NotFoundError("Account not found")
            if first.iduser != second.iduser:
                raise ConflictError("Transfer accounts must belong to the same client")
            if (
                first.statut != StatutCompte.ACTIF
                or second.statut != StatutCompte.ACTIF
            ):
                raise ConflictError("Account is blocked")
            owner = self.users.get_for_update(first.iduser)
            if owner.status != UserStatus.ACTIF:
                raise ConflictError("Account owner is blocked")

            if first.id == data.idcomptesource:
                source, destination = first, second
            else:
                source, destination = second, first
            if source.solde < data.montant:
                raise ConflictError("Insufficient balance")
            if destination.solde + data.montant > Decimal("9999999999999999.99"):
                raise ConflictError("Account balance would exceed its maximum")

            transaction = self.transactions.create(data, Type.VIREMENT)
            detail = self.repo.create(data, transaction.id)
            self.accounts.update_balance(source, source.solde - data.montant)
            self.accounts.update_balance(destination, destination.solde + data.montant)
            response = VirementRead.model_validate(detail)
        log.info("Transfer committed transaction_id=%s", response.idtransaction)
        return response

    def get_virement(self, transaction_id: int) -> VirementRead:
        detail = self.repo.get_by_id(transaction_id)
        if detail is None:
            raise NotFoundError("Transfer not found")
        return VirementRead.model_validate(detail)

    def list_virements(
        self, compte_id: int, offset: int = 0, limit: int = 20
    ) -> list[VirementRead]:
        records = self.repo.list_by_compte(compte_id, offset, limit)
        return [VirementRead.model_validate(record) for record in records]
