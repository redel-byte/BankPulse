from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    SecretStr,
    StringConstraints,
    field_validator,
)

from .user_model import UserStatus

PersonName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]
UserEmail = Annotated[EmailStr, Field(max_length=255)]


class BaseUser(BaseModel):
    model_config = ConfigDict(extra="forbid")

    first_name: PersonName
    last_name: PersonName
    email: UserEmail


class CreateUser(BaseUser):
    password: SecretStr = Field(min_length=8)
    id_role: int = Field(gt=0)


class UpdateUser(BaseModel):
    model_config = ConfigDict(extra="forbid")

    first_name: PersonName | None = None
    last_name: PersonName | None = None
    email: UserEmail | None = None

    @field_validator("first_name", "last_name", "email")
    @classmethod
    def reject_explicit_null(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("Omit this field instead of setting it to null")
        return value


class UserStatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: UserStatus


class UserRead(BaseUser):
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(gt=0)
    status: UserStatus
    id_role: int = Field(gt=0)
