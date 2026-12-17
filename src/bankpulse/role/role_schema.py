from pydantic import BaseModel, ConfigDict, Field

from .role_model import RoleName


class RoleBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: RoleName


class RoleCreate(RoleBase):
    pass


class RoleRead(RoleBase):
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(gt=0)
