from sqlalchemy import ForeignKey, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from bankpulse.core.database import Base


class Virement(Base):
    __tablename__ = "virements"

    idtransaction: Mapped[int] = mapped_column(
        ForeignKey("transactions.idtransaction"),
        primary_key=True
    )

    idcomptesource: Mapped[int] = mapped_column(
        ForeignKey("comptes.idcompte"),
        nullable=False
    )

    idcompte_destination: Mapped[int] = mapped_column(
        ForeignKey("comptes.idcompte"),
        nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "idcomptesource != idcompte_destination",
            name="ck_virement_different_comptes"
        ),
    )

    transaction: Mapped["Transaction"] = relationship()

    compte_source: Mapped["Compte"] = relationship(
        foreign_keys=[idcomptesource]
    )

    compte_destination: Mapped["Compte"] = relationship(
        foreign_keys=[idcompte_destination]
    )