from pydantic import BaseModel, Field, field_validator
from typing import Optional
from uuid import UUID
import re
from enum import Enum





def check_no_spaces(v: str) -> str:
    if " " in v:
        raise ValueError("Поле не должно содержать пробелов")
    return v



# Basic model
class UserBase(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)

# User passwordni update qilishi uchun
class AuthUserUpdate(BaseModel):
    password: str = Field(..., min_length=6)
    @field_validator('password')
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
    




# Response uchun model
class AuthUserRead(UserBase):
    id: UUID
    is_active: bool = True

    class Config:
        from_attributes = True  # Позволяет работать с объектами SQLAlchemy






class LoginUser(BaseModel):
    username: str = Field(..., min_length=3, max_length=15)
    password: str = Field(..., min_length=6)

    @field_validator('password')
    @classmethod
    def validate_password_complexity(cls, v: str) -> str:
        
        if not re.search(r"\d", v):
            raise ValueError('Parolda kamida bitta raqam bo\'lishi kerak')
        
        if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", v):
            raise ValueError('Parolda kamida bitta maxsus belgi bo\'lishi kerak')
            
        return v
    

class AuthRead(BaseModel):
    username: str = Field(..., min_length=3, max_length=30)
    role: str = Field(..., min_length=5, max_length=20)
    access_token: str = Field(..., min_length=3)
    token_type: str = Field(default='Bearer')


# authentificate uchun
class AuthUser(BaseModel):
    username: str = Field(..., min_length=3, max_length=15)
    type: str = Field(..., min_length=5, max_length=100)
    password: str = Field(..., min_length=6)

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
    

