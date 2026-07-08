from src.models.models import Department
from src.schemas.department_schema import DepartmentCreate
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import delete, select, update


async def save_department(form_data:DepartmentCreate, session: AsyncSession):
    new_department = Department(
            title=form_data.title,
        )
    session.add(new_department)

    await session.commit()
    
    await session.refresh(new_department)
    
    return new_department



async def get_all_departments_repo(session: AsyncSession):
    # Работа с БД только здесь
    result = await session.execute(select(Department))
    return result.scalars().all()


async def get_department_by_id_repo(session: AsyncSession, department_id: int):
    result = await session.execute(select(Department).where(Department.id == department_id))
    return result.scalar_one_or_none()


async def update_department_repo(db: AsyncSession, department_id: int, data: dict):
    # Выполняем обновление через запрос или прямое изменение объекта
    stmt = (
        update(Department)
        .where(Department.id == department_id)
        .values(**data)
        .returning(Department)
    )
    result = await db.execute(stmt)
    await db.commit()
    return result.scalar_one_or_none()

async def delete_department_repo(db: AsyncSession, department_id: int):
    stmt = delete(Department).where(Department.id == department_id)
    result = await db.execute(stmt)
    await db.commit()
    return result.rowcount > 0