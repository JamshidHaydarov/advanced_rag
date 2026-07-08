from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from src.models.models import User




async def get_user_by_username(db: AsyncSession, username: str):

    """
    Ищет пользователя в БД по его username.
    Возвращает объект User или None, если не найден.
    """
    query = select(User).where(User.username == username)
    result = await db.execute(query)
    return result.scalar_one_or_none()


async def update_user_password(db: AsyncSession, username: str, password: str):
    try:
        query = (
            update(User)
            .where(User.username == username)
            .values(password=password)
            .execution_options(synchronize_session="fetch")
        )
        result = await db.execute(query)
        await db.commit()
        return result.rowcount > 0
    except Exception as e:
        raise e