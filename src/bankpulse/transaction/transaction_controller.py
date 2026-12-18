import logging
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from bankpulse.compte.compte_model import StatutCompte, TypeCompte
from bankpulse.compte.compte_repository import CompteRepository
from bankpulse.core.exceptions import ConflictError, NotFoundError
from bankpulse.depot.depot_repository import DepotRepository
from bankpulse.depot.depot_schema import CreateDepot, DepotRead
from bankpulse.retrait.retrait_repository import RetraitRepository
from bankpulse.retrait.retrait_schema import CreateRetrait, RetraitRead
from bankpulse.user.user_model import UserStatus
from bankpulse.user.user_repository import UserRepository
from bankpulse.virement.virement_controller import VirementController
from bankpulse.virement.virement_repository import VirementRepository
from bankpulse.virement.virement_schema import CreateVirement, VirementRead

from .transaction_model import Type
from .transaction_repository import TransactionRepository
from .transaction_schema import TransactionRead
from .transaction_service import TransactionService

log = logging.getLogger(__name__)


class TransactionController(TransactionService):
    def __init__(self, repo: TransactionRepository):
        self.repo = repo
        self.accounts = CompteRepository(repo.db)
        self.users = UserRepository(repo.db)
        self.depots = DepotRepository(repo.db)
        self.retraits = RetraitRepository(repo.db)
        self.virements = VirementController(VirementRepository(repo.db))

    def list_transactions(
        self, offset: int = 0, limit: int = 20
    ) -> list[TransactionRead]:
        records = self.repo.list_transactions(offset, limit)
        return [TransactionRead.model_validate(record) for record in records]

    def get_transaction(self, transaction_id: int) -> TransactionRead:
        record = self.repo.get_by_id(transaction_id)
        if record is None:
            raise NotFoundError("Transaction not found")
        return TransactionRead.model_validate(record)

    def _lock_account(self, compte_id: int):
        account = self.accounts.get_for_update(compte_id)
        if account is None:
            raise NotFoundError("Account not found")
        return account

    def _check_account(self, account):
        if account.statut != StatutCompte.ACTIF:
            raise ConflictError("Account is blocked")
        owner = self.users.get_for_update(account.iduser)
        if owner.status != UserStatus.ACTIF:
            raise ConflictError("Account owner is blocked")

    def _check_credit(self, account, amount):
        if account.solde + amount > Decimal("9999999999999999.99"):
            raise ConflictError("Account balance would exceed its maximum")

    def deposit(self, data: CreateDepot) -> DepotRead:
        with self.repo.db.begin():
            account = self._lock_account(data.id_compte)
            self._check_account(account)
            self._check_credit(account, data.montant)
            transaction = self.repo.create(data, Type.DEPOT)
            detail = self.depots.create(data, transaction.id)
            self.accounts.update_balance(account, account.solde + data.montant)
            response = DepotRead.model_validate(detail)
        log.info("Deposit committed transaction_id=%s", response.id_transaction)
        return response

    def withdraw(self, data: CreateRetrait) -> RetraitRead:
        with self.repo.db.begin():
            account = self._lock_account(data.idcompte)
            self._check_account(account)
            if account.solde < data.montant:
                raise ConflictError("Insufficient balance")
            if account.typecompte == TypeCompte.COURANT:
                operation_limit, daily_limit = Decimal(2000), Decimal(5000)
            else:
                operation_limit, daily_limit = Decimal(500), Decimal(1000)
            if data.montant > operation_limit:
                raise ConflictError("Withdrawal exceeds the per-operation limit")

            now = datetime.now(ZoneInfo("Africa/Casablanca"))
            start = now.replace(hour=0, minute=0, second=0, microsecond=0)
            end = start + timedelta(days=1)
            daily_total = self.retraits.total_between(
                account.id, start.astimezone(UTC), end.astimezone(UTC)
            )
            if daily_total + data.montant > daily_limit:
                raise ConflictError("Withdrawal exceeds the daily limit")

            transaction = self.repo.create(data, Type.RETRAIT)
            detail = self.retraits.create(data, transaction.id)
            self.accounts.update_balance(account, account.solde - data.montant)
            response = RetraitRead.model_validate(detail)
        log.info("Withdrawal committed transaction_id=%s", response.idtransaction)
        return response

    def transfer(self, data: CreateVirement) -> VirementRead:
        return self.virements.transfer(data)

    def get_depot(self, transaction_id: int) -> DepotRead:
        detail = self.depots.get_by_id(transaction_id)
        if detail is None:
            raise NotFoundError("Deposit not found")
        return DepotRead.model_validate(detail)

    def list_depots(
        self, compte_id: int, offset: int = 0, limit: int = 20
    ) -> list[DepotRead]:
        records = self.depots.list_by_compte(compte_id, offset, limit)
        return [DepotRead.model_validate(record) for record in records]

    def get_retrait(self, transaction_id: int) -> RetraitRead:
        detail = self.retraits.get_by_id(transaction_id)
        if detail is None:
            raise NotFoundError("Withdrawal not found")
        return RetraitRead.model_validate(detail)

    def list_retraits(
        self, compte_id: int, offset: int = 0, limit: int = 20
    ) -> list[RetraitRead]:
        records = self.retraits.list_by_compte(compte_id, offset, limit)
        return [RetraitRead.model_validate(record) for record in records]

    def get_virement(self, transaction_id: int) -> VirementRead:
        return self.virements.get_virement(transaction_id)

    def list_virements(
        self, compte_id: int, offset: int = 0, limit: int = 20
    ) -> list[VirementRead]:
        return self.virements.list_virements(compte_id, offset, limit)
