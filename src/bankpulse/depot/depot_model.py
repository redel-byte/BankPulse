from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from bankpulse.core.database import Base

if TYPE_CHECKING:
    from bankpulse.compte.compte_model import Compte
    from bankpulse.transaction.transaction_model import Transaction


class Depot(Base):
    __tablename__ = "depots"

    id_transaction: Mapped[int] = mapped_column(
        "idtransaction",
        ForeignKey("transactions.id"),
        primary_key=True,
        autoincrement=False,
    )
    id_compte: Mapped[int] = mapped_column(
        "idcompte", ForeignKey("comptes.id"), index=True
    )

    transaction: Mapped[Transaction] = relationship(back_populates="depot")
    compte: Mapped[Compte] = relationship(back_populates="depots")


Depots = Depot
