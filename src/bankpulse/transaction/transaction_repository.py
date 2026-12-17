from sqlalchemy import select
from sqlalchemy.orm import Session

from .transaction_model import Transaction, Type
from .transaction_schema import CreateTransaction


class TransactionRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, transaction_id: int):
        return self.db.get(Transaction, transaction_id)

    def list_transactions(self, offset: int = 0, limit: int = 20):
        statement = (
            select(Transaction).order_by(Transaction.id).offset(offset).limit(limit)
        )
        return list(self.db.scalars(statement).all())

    def create(self, data: CreateTransaction, transaction_type: Type):
        transaction = Transaction(
            type=transaction_type,
            montant=data.montant,
            motif=data.motif,
        )
        self.db.add(transaction)
        self.db.flush()
        return transaction
