from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from .compte_model import Compte, StatutCompte
from .compte_schema import CompteStatusUpdate, CreateCompte


class CompteRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, compte_id: int):
        return self.db.get(Compte, compte_id)

    def get_for_update(self, compte_id: int):
        statement = select(Compte).where(Compte.id == compte_id).with_for_update()
        return self.db.scalar(statement)

    def list_accounts(
        self, user_id: int | None = None, offset: int = 0, limit: int = 20
    ):
        statement = select(Compte)
        if user_id is not None:
            statement = statement.where(Compte.iduser == user_id)
        statement = statement.order_by(Compte.id).offset(offset).limit(limit)
        return list(self.db.scalars(statement).all())

    def get_by_number(self, number: str):
        return self.db.scalar(select(Compte).where(Compte.numerocompte == number))

    def list_by_user(self, user_id: int):
        statement = select(Compte).where(Compte.iduser == user_id).order_by(Compte.id)
        return list(self.db.scalars(statement).all())

    def create(self, data: CreateCompte, numerocompte: str):
        compte = Compte(
            iduser=data.iduser,
            typecompte=data.typecompte,
            numerocompte=numerocompte,
            statut=StatutCompte.ACTIF,
            solde=Decimal("0.00"),
        )
        self.db.add(compte)
        self.db.flush()
        return compte

    def update_status(self, compte: Compte, data: CompteStatusUpdate):
        compte.statut = data.statut
        self.db.flush()
        return compte

    def update_balance(self, compte: Compte, solde: Decimal):
        compte.solde = solde
        self.db.flush()
        return compte
