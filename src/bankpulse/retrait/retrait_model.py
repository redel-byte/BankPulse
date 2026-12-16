from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from bankpulse.core.database import Base

if TYPE_CHECKING:
    from bankpulse.compte.compte_model import Compte
    from bankpulse.transaction.transaction_model import Transaction


class Retrait(Base):
    __tablename__ = "retraits"

    idtransaction: Mapped[int] = mapped_column(
        ForeignKey("transactions.id"), primary_key=True, autoincrement=False
    )
    idcompte: Mapped[int] = mapped_column(ForeignKey("comptes.id"), index=True)

    transaction: Mapped[Transaction] = relationship(back_populates="retrait")
    compte: Mapped[Compte] = relationship(back_populates="retraits")
