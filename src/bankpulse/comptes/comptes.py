from sqlalchemy import ForeignKey, String, Enum as SqlEnum, Numeric, DateTime, func, UniqueConstraint, CheckConstraint
from sqlalchemy.orm import mapped_column, Mapped, relationship
from bankpulse.core.database import Base
from decimal import Decimal
from enum import Enum
from datetime import datetime

class TypeCompt(str, Enum):
    COURANT = "courant" 
    EPARGNE = "epargne"

class Status(str, Enum):
    ACTIF = "actif"
    BLOQUE = "bloque"

class Comptes(Base):
    __tablename__ = "comptes"

    __table_args__ = UniqueConstraint("iduser", name="uq_user"),CheckConstraint("sold >=0", name="ck_sold_positif")

    id : Mapped[int] = mapped_column(primary_key=True, autoincrement=True, nullable=False, index=True)
    numerocompte : Mapped[str] = mapped_column(String(34), nullable=False, unique=True)
    solde: Mapped[Decimal] = mapped_column(Numeric(18,2), nullable=False, default=Decimal("0.00"))
    typecompte : Mapped[Enum] = mapped_column(SqlEnum(TypeCompt), default= TypeCompt.COURANT)
    status : Mapped[Enum] = mapped_column(SqlEnum(Status), default=Status.ACTIF)
    dateouverture : Mapped[datetime] = mapped_column(DateTime(timezone=True),server_default=func.now())
    iduser : Mapped[int] = mapped_column(ForeignKey("user.id"), nullable=False, unique=True)

    user: Mapped["User"] = relationship(back_populates="comptes")