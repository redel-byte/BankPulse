from typing import List, Optional
from datetime import datetime
from sqlalchemy import ForeignKey, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from bankpulse.core.database import Base



class Affictation(Base):
    __tablename__ = "affictation"

    id : Mapped[int] = mapped_column(primary_key=True, autoincrement=True, index=True)
    id_client: Mapped[int] = mapped_column(ForeignKey("user.id"), unique=True)
    idgestionnaire : Mapped[int] = mapped_column(ForeignKey("user.id"))
    date_affectation : Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)