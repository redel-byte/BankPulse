from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from .compte_model import StatutCompte, TypeCompte


class CreateCompte(BaseModel):
    model_config = ConfigDict(extra="forbid")

    iduser: int = Field(gt=0)
    typecompte: TypeCompte


class CompteStatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    statut: StatutCompte


class CompteRead(CreateCompte):
    model_config = ConfigDict(from_attributes=True)

    id: int
    numerocompte: str
    solde: Decimal
    statut: StatutCompte
    dateouverture: datetime
