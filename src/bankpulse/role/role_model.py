from __future__ import annotations

from enum import Enum
from typing import TYPE_CHECKING

from sqlalchemy import Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from bankpulse.core.database import Base

if TYPE_CHECKING:
    from bankpulse.user.user_model import User


class RoleName(str, Enum):
    CLIENT = "client"
    GESTIONNAIRE = "gestionnaire"
    ADMIN = "admin"


class Role(Base):
    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[RoleName] = mapped_column(
        "nom",
        SQLEnum(
            RoleName,
            name="enum_role",
            values_callable=lambda enum: [item.value for item in enum],
            validate_strings=True,
            create_constraint=True,
        ),
        unique=True,
        nullable=False,
    )
    users: Mapped[list[User]] = relationship(back_populates="role")

    def __repr__(self) -> str:
        return f"Role(id={self.id!r}, name={self.name!r})"
