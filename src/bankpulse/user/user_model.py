from __future__ import annotations

from enum import Enum
from typing import TYPE_CHECKING

from sqlalchemy import Enum as SQLEnum
from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from bankpulse.core.database import Base

if TYPE_CHECKING:
    from bankpulse.affictation.affictation_model import Affectation
    from bankpulse.compte.compte_model import Compte
    from bankpulse.role.role_model import Role


class UserStatus(str, Enum):
    ACTIF = "actif"
    BLOQUE = "bloque"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    first_name: Mapped[str] = mapped_column("prenom", String(100), nullable=False)
    last_name: Mapped[str] = mapped_column("nom", String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[UserStatus] = mapped_column(
        "statut",
        SQLEnum(
            UserStatus,
            name="enum_statut_user",
            values_callable=lambda enum: [item.value for item in enum],
            validate_strings=True,
            create_constraint=True,
        ),
        default=UserStatus.ACTIF,
        nullable=False,
    )
    id_role: Mapped[int] = mapped_column(ForeignKey("roles.id"), index=True)

    role: Mapped[Role] = relationship(back_populates="users")
    comptes: Mapped[list[Compte]] = relationship(back_populates="user")
    affectation_client: Mapped[Affectation | None] = relationship(
        foreign_keys="Affectation.id_client", back_populates="client"
    )
    affectations_gerees: Mapped[list[Affectation]] = relationship(
        foreign_keys="Affectation.idgestionnaire", back_populates="gestionnaire"
    )
