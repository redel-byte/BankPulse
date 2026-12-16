from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, Numeric, Text, func
from sqlalchemy import Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from bankpulse.core.database import Base

if TYPE_CHECKING:
    from bankpulse.depot.depot_model import Depot
    from bankpulse.retrait.retrait_model import Retrait
    from bankpulse.virement.virement_model import Virement


class Type(str, Enum):
    DEPOT = "depot"
    RETRAIT = "retrait"
    VIREMENT = "virement"


class Transaction(Base):
    __tablename__ = "transactions"
    __table_args__ = (
        CheckConstraint("montant > 0", name="ck_transaction_montant_positif"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    type: Mapped[Type] = mapped_column(
        SQLEnum(
            Type,
            name="enum_type_transaction",
            values_callable=lambda enum: [item.value for item in enum],
            validate_strings=True,
            create_constraint=True,
        ),
        nullable=False,
        index=True,
    )
    montant: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )
    motif: Mapped[str | None] = mapped_column(Text, nullable=True)

    depot: Mapped[Depot | None] = relationship(back_populates="transaction")
    retrait: Mapped[Retrait | None] = relationship(back_populates="transaction")
    virement: Mapped[Virement | None] = relationship(back_populates="transaction")
