from fastapi import APIRouter, Depends
from .auth_service import service_login
from src.schemas.auth_user_schema import AuthRead, LoginUser
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import Depends
from src.db.database import get_db


auth_router = APIRouter(tags=["auth"])

@auth_router.post("/login", response_model=AuthRead)
async def login(
    form_data: LoginUser, 
    db: AsyncSession = Depends(get_db),
):
    return await service_login(form_data, db=db)