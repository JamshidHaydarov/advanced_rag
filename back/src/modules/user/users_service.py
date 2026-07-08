from pathlib import Path

from fastapi import HTTPException, status



from src.schemas.user_schema import CreateUser
from .users_repo import delete_user_repo, get_all_users_repo, get_user_by_id_repo, get_user_by_username_repo, save_user
from sqlalchemy.ext.asyncio import AsyncSession
from passlib.context import CryptContext
from .users_repo import update_user_password
import src.utils.auth as auth_utils


pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")

BASE_DIR = Path(__file__).resolve().parent.parent.parent
UPLOAD_DIR = BASE_DIR / "files"



async def update_password(password: str, username: str, db: AsyncSession):
    user = await get_user_by_username_repo(db=db, username=username)

    hashed_password = pwd_context.hash(password)
    try:
        await update_user_password(db=db, user=user, hashed_password=hashed_password)
        return HTTPException(status_code=status.HTTP_200_OK, detail="Password changed successfully")

    except Exception as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=e) 
    
    

async def service_create_token(data: CreateUser, db: AsyncSession, role: str): 
    
    user = await get_user_by_username_repo(db, data.username)
    
    if user:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Bunday username ostida foydalanuvchi mavjud.")
    access_token = auth_utils.create_token({"username": data.username})
    hashed_password = pwd_context.hash(data.password)    
    try:
        await save_user(db=db, data=data, hashed_password=hashed_password, role=role)
    
        return HTTPException(status_code=status.HTTP_201_CREATED, detail="Foydalanuvchi muvaffaqiyatli yaratildi.", headers=access_token)
    except:
        return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Bunday id ostida bolim topilmadi.")


async def get_users_service(db: AsyncSession):
    return await get_all_users_repo(db)

async def get_user_by_id_service(db: AsyncSession, user_id: int):
    user = await get_user_by_id_repo(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

async def delete_user_service(db: AsyncSession, user_id: int):
    success = await delete_user_repo(db, user_id)
    if not success:
        raise HTTPException(status_code=404, detail="User not found")
    return HTTPException(status_code=status.HTTP_204_NO_CONTENT, detail="User deleted successfully")



