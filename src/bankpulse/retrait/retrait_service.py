from abc import ABC, abstractmethod

from .retrait_schema import CreateRetrait, RetraitRead


class RetraitService(ABC):
    @abstractmethod
    def withdraw(self, data: CreateRetrait) -> RetraitRead:
        pass

    @abstractmethod
    def get_retrait(self, transaction_id: int) -> RetraitRead:
        pass

    @abstractmethod
    def list_retraits(
        self, compte_id: int, offset: int = 0, limit: int = 20
    ) -> list[RetraitRead]:
        pass
