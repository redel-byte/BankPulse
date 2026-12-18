from pydantic import BaseModel, ConfigDict, Field

from bankpulse.transaction.transaction_schema import CreateTransaction, TransactionRead


class CreateDepot(CreateTransaction):
    id_compte: int = Field(gt=0)


class DepotRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_transaction: int
    id_compte: int
    transaction: TransactionRead
