from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy import Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from bankpulse.core.database import Base

if TYPE_CHECKING:
    from bankpulse.depot.depot_model import Depot
    from bankpulse.retrait.retrait_model import Retrait
    from bankpulse.user.user_model import User
    from bankpulse.virement.virement_model import Virement


class TypeCompte(str, Enum):
    COURANT = "courant"
    EPARGNE = "epargne"


class StatutCompte(str, Enum):
    ACTIF = "actif"
    BLOQUE = "bloque"


class Compte(Base):
    __tablename__ = "comptes"

    __table_args__ = (
        UniqueConstraint("iduser", "typecompte", name="uq_user_type_compte"),
        CheckConstraint("solde >= 0", name="ck_solde_positif"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    numerocompte: Mapped[str] = mapped_column(String(34), unique=True, nullable=False)

    solde: Mapped[Decimal] = mapped_column(
        Numeric(18, 2), server_default="0", nullable=False
    )

    typecompte: Mapped[TypeCompte] = mapped_column(
        SQLEnum(
            TypeCompte,
            name="enum_type_compte",
            values_callable=lambda e: [item.value for item in e],
            validate_strings=True,
            create_constraint=True,
        ),
        nullable=False,
    )

    statut: Mapped[StatutCompte] = mapped_column(
        SQLEnum(
            StatutCompte,
            name="enum_statut_compte",
            values_callable=lambda e: [item.value for item in e],
            validate_strings=True,
            create_constraint=True,
        ),
        nullable=False,
    )

    dateouverture: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    iduser: Mapped[int] = mapped_column(
        ForeignKey("users.id"), nullable=False, index=True
    )

    user: Mapped[User] = relationship(back_populates="comptes")

    depots: Mapped[list[Depot]] = relationship(back_populates="compte")
    retraits: Mapped[list[Retrait]] = relationship(back_populates="compte")
    virements_envoyes: Mapped[list[Virement]] = relationship(
        foreign_keys="Virement.idcomptesource", back_populates="compte_source"
    )
    virements_recus: Mapped[list[Virement]] = relationship(
        foreign_keys="Virement.idcompte_destination",
        back_populates="compte_destination",
    )
