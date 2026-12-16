from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from bankpulse.core.database import Base



class Depots(Base):
    __tablename__ = "depots"

    
    id_transaction : Mapped[int] = mapped_column(primary_key=True, nullable=False, index=True)
    id_compte : Mapped[int] = mapped_column(ForeignKey("comptes.id"), index=True, nullable=False)
    

    