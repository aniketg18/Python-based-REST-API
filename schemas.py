from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class MovieCreate(BaseModel):
    """Fields accepted when creating a movie."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=200)
    year: int | None = Field(default=None, ge=1870, le=2100)
    plot: str | None = Field(default=None, max_length=5000)
    genres: list[str] = Field(default_factory=list, max_length=50)


class MovieUpdate(BaseModel):
    """Fields accepted for a complete PUT replacement."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=200)
    year: int | None = Field(default=None, ge=1870, le=2100)
    plot: str | None = Field(default=None, max_length=5000)
    genres: list[str] = Field(default_factory=list, max_length=50)


class MoviePatch(BaseModel):
    """Optional fields accepted for a partial PATCH update."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: str | None = Field(default=None, min_length=1, max_length=200)
    year: int | None = Field(default=None, ge=1870, le=2100)
    plot: str | None = Field(default=None, max_length=5000)
    genres: list[str] | None = Field(default=None, max_length=50)

    @model_validator(mode="after")
    def validate_patch(self):
        if not self.model_fields_set:
            raise ValueError("Provide at least one field to update.")

        for field_name in self.model_fields_set:
            if getattr(self, field_name) is None:
                raise ValueError(
                    f"'{field_name}' cannot be null in a PATCH request."
                )

        return self


# Authentication and login
class UserRole(str, Enum):
    """Roles supported by the API."""
    USER = "user"
    ADMIN = "admin"


class UserSignup(BaseModel):
    """Input accepted when registering a new user."""
    model_config = ConfigDict(extra="forbid")

    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        value = value.strip().lower()

        if "@" not in value:
            raise ValueError("Enter a valid email address.")

        local_part, domain = value.rsplit("@", 1)

        if not local_part or "." not in domain:
            raise ValueError("Enter a valid email address.")

        if domain.startswith(".") or domain.endswith("."):
            raise ValueError("Enter a valid email address.")

        return value


class UserLogin(BaseModel):
    """Credentials accepted when logging in."""
    model_config = ConfigDict(extra="forbid")

    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class UserResponse(BaseModel):
    """Safe user details returned by the API."""
    id: str
    email: str
    role: UserRole


class TokenResponse(BaseModel):
    """Access and refresh tokens returned by authentication endpoints."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class RefreshRequest(BaseModel):
    """Refresh token submitted to obtain a new token pair."""

    model_config = ConfigDict(extra="forbid")

    refresh_token: str = Field(min_length=1)

