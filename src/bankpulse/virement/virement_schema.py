from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from bankpulse.transaction.transaction_schema import CreateTransaction, TransactionRead


class CreateVirement(CreateTransaction):
    idcomptesource: int = Field(gt=0)
    idcompte_destination: int = Field(gt=0)

    @model_validator(mode="after")
    def different_accounts(self) -> Self:
        if self.idcomptesource == self.idcompte_destination:
            raise ValueError("Source and destination accounts must differ")
        return self


class VirementRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    idtransaction: int
    idcomptesource: int
    idcompte_destination: int
    transaction: TransactionRead
