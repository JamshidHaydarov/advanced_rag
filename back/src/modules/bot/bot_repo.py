from src.utils.user_crud import update_user_password
from sqlalchemy.ext.asyncio import AsyncSession

async def update_password_in_db(password: str, username: str, session: AsyncSession):
    return await update_user_password(password=password, username=username, db=session)
        
