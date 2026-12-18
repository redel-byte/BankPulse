from pydantic import BaseModel, ConfigDict, Field

from bankpulse.transaction.transaction_schema import CreateTransaction, TransactionRead


class CreateRetrait(CreateTransaction):
    idcompte: int = Field(gt=0)


class RetraitRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    idtransaction: int
    idcompte: int
    transaction: TransactionRead
