from fastapi import APIRouter, Depends, HTTPException, status

from src.db.database import get_db
from src.models.models import User
from src.schemas.department_schema import DepartmentCreate, DepartmentRead, DepartmentUpdate
from src.utils.auth import get_current_user, role_required

from sqlalchemy.ext.asyncio import AsyncSession

from .departments_service import create_department, delete_department, get_department_by_id, get_departments, update_department

from typing import List


departments_router = APIRouter()


@departments_router.post("/create", response_model=DepartmentRead)
async def create(
    form_data: DepartmentCreate, 
    current_user = Depends(get_current_user), 
    db: AsyncSession = Depends(get_db), 
    user: User = Depends(role_required(["ADMIN", "SUPERUSER"])),
    
):
    return await create_department(form_data, db)

# 2. READ (Список)
@departments_router.get("/", response_model=List[DepartmentRead])
async def read_all(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user),
):
    return await get_departments(db)

# 3. READ (Один элемент)
@departments_router.get("/{department_id}", response_model=DepartmentRead)
async def read_one(
    department_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user),
    user: User = Depends(role_required(["ADMIN", "SUPERUSER"]))
):
    department = await get_department_by_id(db, department_id)
    return department


# 4. UPDATE
@departments_router.patch("/update/{department_id}", response_model=DepartmentRead)
async def update(
    department_id: int,
    form_data: DepartmentUpdate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(role_required(["ADMIN", "SUPERUSER"])),
):
    return await update_department(db, department_id, form_data)

# 5. DELETE
@departments_router.delete("/delete/{department_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete(
    department_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(role_required(["ADMIN", "SUPERUSER"]))
):
    return await delete_department(db, department_id)
     