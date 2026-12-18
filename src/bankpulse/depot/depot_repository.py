from sqlalchemy import select
from sqlalchemy.orm import Session

from .depot_model import Depot
from .depot_schema import CreateDepot


class DepotRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, transaction_id: int):
        return self.db.get(Depot, transaction_id)

    def list_by_compte(self, compte_id: int, offset: int = 0, limit: int = 20):
        statement = (
            select(Depot)
            .where(Depot.id_compte == compte_id)
            .order_by(Depot.id_transaction)
            .offset(offset)
            .limit(limit)
        )
        return list(self.db.scalars(statement).all())

    def create(self, data: CreateDepot, transaction_id: int):
        depot = Depot(id_transaction=transaction_id, id_compte=data.id_compte)
        self.db.add(depot)
        self.db.flush()
        return depot
