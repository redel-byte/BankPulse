from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from bankpulse.core.database import Base

if TYPE_CHECKING:
    from bankpulse.user.user_model import User


class Affectation(Base):
    __tablename__ = "affectations"

    id: Mapped[int] = mapped_column(primary_key=True)
    id_client: Mapped[int] = mapped_column(
        "idclient", ForeignKey("users.id"), unique=True
    )
    idgestionnaire: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    date_affectation: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    client: Mapped[User] = relationship(
        foreign_keys=[id_client], back_populates="affectation_client"
    )
    gestionnaire: Mapped[User] = relationship(
        foreign_keys=[idgestionnaire], back_populates="affectations_gerees"
    )


# Preserve existing imports while correcting the entity's spelling.
Affictation = Affectation
