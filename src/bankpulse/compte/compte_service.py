from abc import ABC, abstractmethod

from .compte_schema import CompteRead, CompteStatusUpdate, CreateCompte


class CompteService(ABC):
    @abstractmethod
    def list_accounts(
        self, user_id: int | None = None, offset: int = 0, limit: int = 20
    ) -> list[CompteRead]:
        pass

    @abstractmethod
    def get_account(self, compte_id: int) -> CompteRead:
        pass

    @abstractmethod
    def create_account(self, data: CreateCompte) -> CompteRead:
        pass

    @abstractmethod
    def change_status(self, compte_id: int, data: CompteStatusUpdate) -> CompteRead:
        pass
