from abc import ABC, abstractmethod

from .depot_schema import CreateDepot, DepotRead


class DepotService(ABC):
    @abstractmethod
    def deposit(self, data: CreateDepot) -> DepotRead:
        pass

    @abstractmethod
    def get_depot(self, transaction_id: int) -> DepotRead:
        pass

    @abstractmethod
    def list_depots(
        self, compte_id: int, offset: int = 0, limit: int = 20
    ) -> list[DepotRead]:
        pass
