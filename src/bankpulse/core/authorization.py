"""Resource authorization for the HTTP API, using the authentication read session."""

from typing import Annotated

from fastapi import Depends, HTTPException
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from bankpulse.affictation.affictation_model import Affectation
from bankpulse.compte.compte_model import Compte
from bankpulse.core.rbac import get_auth_db, get_current_user
from bankpulse.depot.depot_model import Depot
from bankpulse.retrait.retrait_model import Retrait
from bankpulse.role.role_model import Role, RoleName
from bankpulse.transaction.transaction_model import Transaction
from bankpulse.user.user_model import User
from bankpulse.virement.virement_model import Virement


class Authorization:
    def __init__(self, user: User, db: Session):
        self.user = user
        self.db = db

    def require(self, *roles: RoleName) -> None:
        if self.user.role.name not in roles:
            raise HTTPException(
                403, "You do not have permission to perform this action."
            )

    def user_scope(self):
        statement = select(User.id)
        if self.user.role.name == RoleName.ADMIN:
            return statement
        if self.user.role.name == RoleName.GESTIONNAIRE:
            return statement.where(
                User.id.in_(
                    select(Affectation.id_client).where(
                        Affectation.idgestionnaire == self.user.id
                    )
                )
            )
        self.require(RoleName.CLIENT)
        return statement.where(User.id == self.user.id)

    def check_user(self, user_id: int) -> None:
        if self.db.scalar(self.user_scope().where(User.id == user_id)) is None:
            raise HTTPException(404, "User not found")

    def account_scope(self):
        return select(Compte.id).where(Compte.iduser.in_(self.user_scope()))

    def check_account(self, compte_id: int) -> None:
        if self.db.scalar(self.account_scope().where(Compte.id == compte_id)) is None:
            raise HTTPException(404, "Account not found")

    def transaction_scope(self):
        accounts = self.account_scope()
        return or_(
            Transaction.id.in_(
                select(Depot.id_transaction).where(Depot.id_compte.in_(accounts))
            ),
            Transaction.id.in_(
                select(Retrait.idtransaction).where(Retrait.idcompte.in_(accounts))
            ),
            Transaction.id.in_(
                select(Virement.idtransaction).where(
                    or_(
                        Virement.idcomptesource.in_(accounts),
                        Virement.idcompte_destination.in_(accounts),
                    )
                )
            ),
        )

    def check_transaction(self, transaction_id: int) -> None:
        statement = select(Transaction.id).where(Transaction.id == transaction_id)
        if self.user.role.name != RoleName.ADMIN:
            statement = statement.where(self.transaction_scope())
        if self.db.scalar(statement) is None:
            raise HTTPException(404, "Transaction not found")

    def list_users(self, offset: int, limit: int):
        statement = select(User).where(User.id.in_(self.user_scope()))
        return list(
            self.db.scalars(
                statement.order_by(User.id).offset(offset).limit(limit)
            ).all()
        )

    def list_accounts(self, user_id: int | None, offset: int, limit: int):
        statement = select(Compte).where(Compte.id.in_(self.account_scope()))
        if user_id is not None:
            statement = statement.where(Compte.iduser == user_id)
        return list(
            self.db.scalars(
                statement.order_by(Compte.id).offset(offset).limit(limit)
            ).all()
        )

    def list_transactions(self, offset: int, limit: int):
        statement = select(Transaction)
        if self.user.role.name != RoleName.ADMIN:
            statement = statement.where(self.transaction_scope())
        return list(
            self.db.scalars(
                statement.order_by(Transaction.id).offset(offset).limit(limit)
            ).all()
        )

    def check_creation_role(self, role_id: int) -> None:
        self.require(RoleName.ADMIN, RoleName.GESTIONNAIRE)
        role = self.db.get(Role, role_id)
        if role is None:
            raise HTTPException(400, "Role does not exist")
        if (
            self.user.role.name == RoleName.GESTIONNAIRE
            and role.name != RoleName.CLIENT
        ):
            raise HTTPException(403, "Managers may only create clients.")


def get_authorization(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_auth_db)],
) -> Authorization:
    return Authorization(user, db)


Access = Annotated[Authorization, Depends(get_authorization)]
