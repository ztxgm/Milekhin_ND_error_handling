import re
from typing import Any

from pydantic import BaseModel, EmailStr, Field, field_validator


class ErrorResponse(BaseModel):
    status_code: int
    error_type: str
    message: str
    details: Any | None = None


class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    age: int = Field(..., gt=18)  # больше 18
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=16)
    phone: str | None = "Unknown"

    @field_validator("password")
    @classmethod
    def password_complexity(cls, value: str) -> str:
        if not re.search(r"\d", value):
            raise ValueError("Password must contain at least one digit")
        if not re.search(r"[^\w\s]", value):
            raise ValueError("Password must contain at least one special character")
        return value


class ValidationErrorDetail(BaseModel):
    field: str
    message: str
    code: str


class ProblemDetails(BaseModel):
    type: str = "https://example.com/problems/validation-error"
    title: str = "Validation Error"
    status: int = 422
    detail: str = "The request body failed validation."
    instance: str
    errors: list[ValidationErrorDetail] | None = None
