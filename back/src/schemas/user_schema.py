from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator
import re


class UserRead(BaseModel):
    id: int
    username: str
    role: str
    department_id: Optional[int] = None
    model_config = ConfigDict(from_attributes=True)

def check_no_spaces(v: str) -> str:
    if " " in v:
        raise ValueError("Поле не должно содержать пробелов")
    return v


class CreateUser(BaseModel):
    username: str =  Field(..., min_length=3, max_length=30)
    password: str = Field(..., min_length=6)
    role: Optional[str] = Field(default=None, description="Роль пользователя в системе")
    department_id : Optional[int] = None
    @field_validator('username', 'password')
    @classmethod
    def validate_no_spaces(cls, v: str) -> str:
        return check_no_spaces(v)
    
    
    @field_validator('password')
    @classmethod
    def validate_password_complexity(cls, v: str) -> str:
        if not re.search(r"\d", v):
            raise ValueError('Parolda kamida bitta raqam bo\'lishi kerak')
        
        if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", v):
            raise ValueError('Parolda kamida bitta maxsus belgi bo\'lishi kerak')
        return v