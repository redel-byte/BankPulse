from pydantic import BaseModel, ConfigDict, EmailStr, SecretStr


class LoginSchema(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    email: EmailStr
    password: SecretStr


# Keep the original name available to existing callers.
LoginShema = LoginSchema


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshTokenRequist(BaseModel):
    refresh_token: str
    token_type: str = "refresh"


class RefreshTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
