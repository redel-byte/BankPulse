from typing import Optional, List
from sqlalchemy import String, Enum as SqlEnum, Numeric, DateTime, CheckConstraint, func, Text 
from datetime import datetime
from sqlalchemy.orm import Mapped, mapped_column
from enum import Enum
from decimal import Decimal
from bankpulse.core.database import Base


class Type(str, Enum):
    DEPOT = 'depot'
    RETRAIT = 'retrait'
    VIREMENT = 'virement'

class Transaction(Base):

    __tablename__ = "transactions"

    __table_args__ = CheckConstraint("montant > 0")

    
    id : Mapped[int] = mapped_column(primary_key=True, nullable=False, autoincrement=True, index=True)
    type: Mapped[Enum] = mapped_column(SqlEnum(Type), nullable=False)
    montant: Mapped[Decimal] = mapped_column(Numeric(18,2),nullable=False, default=Decimal("0.00"))
    date: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    motif: Mapped[str | None] = mapped_column(Text,nullable=True)

    
    # defined the relation between affictation and depot , affictation and retrais finnelly affictation and virement

    
    
    
