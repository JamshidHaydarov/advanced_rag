from .departments_repo import delete_department_repo, get_all_departments_repo, get_department_by_id_repo, save_department, update_department_repo
from src.schemas.department_schema import DepartmentCreate, DepartmentUpdate
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession


async def create_department(form_data: DepartmentCreate, session: AsyncSession):
    await save_department(form_data, session)
    return HTTPException(status_code=status.HTTP_201_CREATED, detail="Department created successfully")


async def get_departments(session: AsyncSession):
    return await get_all_departments_repo(session)


async def get_department_by_id(session: AsyncSession, department_id: int):
    department = await get_department_by_id_repo(session, department_id)
    
    if not department:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail=f"Department with id {department_id} not found"
        )
    
    return department

async def update_department(db: AsyncSession, department_id: int, form_data: DepartmentUpdate):
    # Проверяем существование
    existing = await get_department_by_id_repo(db, department_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Department not found")
    
    # Обновляем (исключаем None, чтобы не перезаписать данные пустыми значениями)
    update_data = form_data.model_dump(exclude_unset=True)
    return await update_department_repo(db, department_id, update_data)

async def delete_department(db: AsyncSession, department_id: int):
    success = await delete_department_repo(db, department_id)
    if not success:
        raise HTTPException(status_code=404, detail="Department not found")
    return HTTPException(status_code=status.HTTP_204_NO_CONTENT, detail="Department deleted successfully")
