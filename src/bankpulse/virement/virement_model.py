from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from bankpulse.core.database import Base

if TYPE_CHECKING:
    from bankpulse.compte.compte_model import Compte
    from bankpulse.transaction.transaction_model import Transaction


class Virement(Base):
    __tablename__ = "virements"

    __table_args__ = (
        CheckConstraint(
            "idcomptesource != idcompte_destination",
            name="ck_virement_comptes_differents",
        ),
    )

    idtransaction: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("transactions.id"),
        primary_key=True,
        autoincrement=False,
    )

    idcomptesource: Mapped[int] = mapped_column(
        ForeignKey("comptes.id"),
        nullable=False,
        index=True,
    )

    idcompte_destination: Mapped[int] = mapped_column(
        ForeignKey("comptes.id"),
        nullable=False,
        index=True,
    )

    transaction: Mapped[Transaction] = relationship(back_populates="virement")

    compte_source: Mapped[Compte] = relationship(
        foreign_keys=[idcomptesource], back_populates="virements_envoyes"
    )

    compte_destination: Mapped[Compte] = relationship(
        foreign_keys=[idcompte_destination], back_populates="virements_recus"
    )
