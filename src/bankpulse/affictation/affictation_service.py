from abc import ABC, abstractmethod

from .affictation_schema import AffectationRead, CreateAffectation, UpdateAffectation


class AffectationService(ABC):
    @abstractmethod
    def list_affectations(
        self, offset: int = 0, limit: int = 20
    ) -> list[AffectationRead]:
        pass

    @abstractmethod
    def get_affectation(self, affectation_id: int) -> AffectationRead:
        pass

    @abstractmethod
    def create_affectation(self, data: CreateAffectation) -> AffectationRead:
        pass

    @abstractmethod
    def update_affectation(
        self, affectation_id: int, data: UpdateAffectation
    ) -> AffectationRead:
        pass
