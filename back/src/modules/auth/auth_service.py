import src.utils.auth as auth_utils
from .auth_repo import get_user_by_username_repo
from fastapi import  HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from src.schemas.auth_user_schema import LoginUser
from fastapi import HTTPException, status
from passlib.context import CryptContext



pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")

    

 

async def service_login(data: LoginUser, db: AsyncSession):
    username = data.username
    plain_password = data.password
    
    user = await get_user_by_username_repo(db, username)
    

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password"
        )
    
    
    
    
    if not pwd_context.verify(plain_password, user.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password"
        )

    
    access_token = auth_utils.create_token({"username": username})


    return {"username": username, "role": user.role, "access_token": access_token, "token_type": "Bearer"}

