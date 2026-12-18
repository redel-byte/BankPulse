from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from .virement_model import Virement
from .virement_schema import CreateVirement


class VirementRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, transaction_id: int):
        return self.db.get(Virement, transaction_id)

    def list_by_compte(self, compte_id: int, offset: int = 0, limit: int = 20):
        statement = (
            select(Virement)
            .where(
                or_(
                    Virement.idcomptesource == compte_id,
                    Virement.idcompte_destination == compte_id,
                )
            )
            .order_by(Virement.idtransaction)
            .offset(offset)
            .limit(limit)
        )
        return list(self.db.scalars(statement).all())

    def create(self, data: CreateVirement, transaction_id: int):
        virement = Virement(
            idtransaction=transaction_id,
            idcomptesource=data.idcomptesource,
            idcompte_destination=data.idcompte_destination,
        )
        self.db.add(virement)
        self.db.flush()
        return virement
