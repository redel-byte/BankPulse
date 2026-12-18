from abc import ABC, abstractmethod

from .virement_schema import CreateVirement, VirementRead


class VirementService(ABC):
    @abstractmethod
    def transfer(self, data: CreateVirement) -> VirementRead:
        pass

    @abstractmethod
    def get_virement(self, transaction_id: int) -> VirementRead:
        pass

    @abstractmethod
    def list_virements(
        self, compte_id: int, offset: int = 0, limit: int = 20
    ) -> list[VirementRead]:
        pass
