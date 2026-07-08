from sqlalchemy.ext.asyncio import AsyncSession
from src.schemas.user_schema import CreateUser
from src.utils.user_crud import get_user_by_username
from sqlalchemy import delete, select, update
from src.models.models import File, User


async def get_user_by_username_repo(db: AsyncSession, username: str):
   return await get_user_by_username(db=db, username=username)



async def update_user_password(db: AsyncSession, user, hashed_password):
    query = (
        update(User)
        .where(User.username == user.username)
        .values(password=hashed_password)
    )
   
    await db.execute(query)
    await db.commit()

    return


async def save_user(db: AsyncSession, data: CreateUser, hashed_password, role):
    try:
        if role == "ADMIN":
            new_user = User(
                username=data.username,
                password=hashed_password,
                role=data.role,
                department_id=data.department_id
            )
            
        elif role == "SUPERUSER":
                new_user = User(
                username=data.username,
                password=hashed_password,
                role="USER",
                department_id=data.department_id

            )
        
        db.add(new_user)
        await db.commit()
        
        # 4. Обновляем объект, чтобы получить ID из БД (если нужно)
        await db.refresh(new_user)
        return new_user

    except Exception as e:
        raise e


async def get_all_users_repo(db: AsyncSession):
    result = await db.execute(select(User))
    return result.scalars().all()

async def get_user_by_id_repo(db: AsyncSession, user_id: int):
    result = await db.execute(select(User).where(User.id == user_id))
    return result.scalar_one_or_none()

async def delete_user_repo(db: AsyncSession, user_id: int):
    stmt = delete(User).where(User.id == user_id)
    result = await db.execute(stmt)
    await db.commit()
    return result.rowcount > 0


