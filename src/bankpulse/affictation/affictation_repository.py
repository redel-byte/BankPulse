from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .affictation_model import Affectation
from .affictation_schema import CreateAffectation, UpdateAffectation


class AffectationRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, affectation_id: int):
        return self.db.get(Affectation, affectation_id)

    def get_by_client(self, client_id: int):
        statement = select(Affectation).where(Affectation.id_client == client_id)
        return self.db.scalar(statement)

    def list_affectations(self, offset: int = 0, limit: int = 20):
        statement = (
            select(Affectation).order_by(Affectation.id).offset(offset).limit(limit)
        )
        return list(self.db.scalars(statement).all())

    def create(self, data: CreateAffectation):
        affectation = Affectation(
            id_client=data.id_client,
            idgestionnaire=data.idgestionnaire,
        )
        self.db.add(affectation)
        self.db.flush()
        return affectation

    def update(self, affectation: Affectation, data: UpdateAffectation):
        affectation.idgestionnaire = data.idgestionnaire
        affectation.date_affectation = func.now()
        self.db.flush()
        return affectation
