from pydantic import BaseModel, Field, field_validator
from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional

class DepartmentBase(BaseModel):
    id: int
    title: str = Field(..., min_length=5, max_length=100)
    


class DepartmentCreate(BaseModel):
    title: str = Field(..., min_length=5, max_length=100)





# Модель для чтения: включает системные поля
class DepartmentRead(DepartmentBase):
    id: int
    title: str
    created_at: datetime
    updated_at: Optional[datetime] = None

    # Конфигурация для работы с ORM моделями SQLAlchemy
    model_config = ConfigDict(from_attributes=True)


class DepartmentUpdate(BaseModel):
    title: Optional[str] = None

    @field_validator("title")
    def name_must_not_be_empty(cls, v):
        if v is not None and len(v.strip()) == 0:
            raise ValueError("Nomi bo'sh bo'lishi mumkin emas.")
        return v