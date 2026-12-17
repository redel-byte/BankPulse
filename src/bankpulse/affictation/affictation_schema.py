from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CreateAffectation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id_client: int = Field(gt=0)
    idgestionnaire: int = Field(gt=0)


class UpdateAffectation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    idgestionnaire: int = Field(gt=0)


class AffectationRead(CreateAffectation):
    model_config = ConfigDict(from_attributes=True)

    id: int
    date_affectation: datetime
