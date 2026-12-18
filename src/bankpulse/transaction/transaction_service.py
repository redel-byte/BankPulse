from abc import abstractmethod

from bankpulse.depot.depot_service import DepotService
from bankpulse.retrait.retrait_service import RetraitService
from bankpulse.virement.virement_service import VirementService

from .transaction_schema import TransactionRead


# One shared controller implements all financial operations.
class TransactionService(DepotService, RetraitService, VirementService):
    @abstractmethod
    def list_transactions(
        self, offset: int = 0, limit: int = 20
    ) -> list[TransactionRead]:
        pass

    @abstractmethod
    def get_transaction(self, transaction_id: int) -> TransactionRead:
        pass
