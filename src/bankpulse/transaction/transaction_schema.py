from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from .transaction_model import Type


class CreateTransaction(BaseModel):
    """Common operation fields; each operation schema adds its accounts."""

    model_config = ConfigDict(extra="forbid")

    montant: Decimal = Field(gt=0, max_digits=18, decimal_places=2)
    motif: str | None = None


class TransactionRead(CreateTransaction):
    model_config = ConfigDict(from_attributes=True)

    id: int
    type: Type
    date: datetime
