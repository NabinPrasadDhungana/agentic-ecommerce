import uuid

from pydantic import BaseModel, EmailStr, Field, root_validator


class UserBase(BaseModel):
    email: EmailStr = Field(..., json_schema_extra={"example": "john.doe@exmaple.com"})
    first_name: str | None = Field(None, json_schema_extra={"example": "John"})
    last_name: str | None = Field(None, json_schema_extra={"example": "Doe"})
    is_active: bool | None = Field(None, json_schema_extra={"example": True})

    class Config:
        from_attributes = True


class UserCreate(UserBase):
    email: EmailStr = Field(..., json_schema_extra={"example": "john.doe@example.com"})
    password: str = Field(..., json_schema_extra={"example": "SecurePassword&*1234"})


class UserUpdate(UserBase):
    email: EmailStr = Field(..., json_schema_extra={"example": "john.doe@example.com"})
    first_name: str | None = Field(None, json_schema_extra={"example": "John"})
    last_name: str | None = Field(None, json_schema_extra={"example": "Doe"})
    is_active: bool | None = Field(None, json_schema_extra={"example": True})

    @root_validator(pre=True)
    def check_at_least_one_value(cls, values):
        if not any(values.values()):
            raise ValueError("At least one field must be provided for update")
        return values


class UserResponse(UserBase):
    id: uuid.UUID = Field(
        ..., validation_alias="uuid", json_schema_extra={"example": str(uuid.uuid4())}
    )
    email: EmailStr = Field(..., json_schema_extra={"example": "john.doe@example.com"})
    first_name: str | None = Field(
        None, min_length=3, pattern=r"^[\w-]+$", json_schema_extra={"example": "John"}
    )
    last_name: str | None = Field(
        None, min_length=3, pattern=r"^[\w-]+$", json_schema_extra={"example": "Doe"}
    )


class LoginRequest(BaseModel):
    email: str = Field(..., json_schema_extra={"example": "john.doe@example.com"})
    password: str = Field(..., json_schema_extra={"example": "SecurePassword&*1234"})


class ErrorResponse(BaseModel):
    error: str = Field(..., json_schema_extra={"example": "Not Found"})
    details: str | None = Field(
        None, json_schema_extra={"example": "The requested resource was not found."}
    )
