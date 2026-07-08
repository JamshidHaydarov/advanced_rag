from sqlalchemy.ext.asyncio import AsyncSession
from src.schemas.auth_user_schema import AuthUser

from src.models.models import User
from src.models.models import User

from src.utils.user_crud import get_user_by_username



async def get_user_by_username_repo(db: AsyncSession, username: str):
   return await get_user_by_username(db=db, username=username)






