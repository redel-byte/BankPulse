from typing import Optional, List
from sqlalchemy import String, ForeignKey, Enum as SqlEnum
from sqlalchemy.orm import mapped_column, Mapped, relationship
from bankpulse.core.database import Base, get_db
from enum import Enum

class UserStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"



class User(Base):
    __tablename__ = "user"

    id: Mapped[int] = mapped_column(primary_key=True , autoincrement=True, index=True)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False, hash=True)
    status : Mapped[UserStatus] = mapped_column(SqlEnum(UserStatus), default=UserStatus.ACTIVE)
    id_role : Mapped[int] = mapped_column(ForeignKey("roles.id"), nullable=False)
    

    role: Mapped["Role"] = relationship(back_populates="users")
    compte: Mapped["Compte"] = relationship(back_populates="compte")