from sqlalchemy import func, select
from sqlalchemy.orm import Session

from bankpulse.transaction.transaction_model import Transaction

from .retrait_model import Retrait
from .retrait_schema import CreateRetrait


class RetraitRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, transaction_id: int):
        return self.db.get(Retrait, transaction_id)

    def list_by_compte(self, compte_id: int, offset: int = 0, limit: int = 20):
        statement = (
            select(Retrait)
            .where(Retrait.idcompte == compte_id)
            .order_by(Retrait.idtransaction)
            .offset(offset)
            .limit(limit)
        )
        return list(self.db.scalars(statement).all())

    def create(self, data: CreateRetrait, transaction_id: int):
        retrait = Retrait(idtransaction=transaction_id, idcompte=data.idcompte)
        self.db.add(retrait)
        self.db.flush()
        return retrait

    def total_between(self, compte_id: int, start, end):
        statement = (
            select(func.coalesce(func.sum(Transaction.montant), 0))
            .join(Retrait, Retrait.idtransaction == Transaction.id)
            .where(
                Retrait.idcompte == compte_id,
                Transaction.date >= start,
                Transaction.date < end,
            )
        )
        return self.db.scalar(statement)
