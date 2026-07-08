from fastapi import APIRouter, Depends, UploadFile, File as FastAPIFile
from minio import Minio
from sqlalchemy.ext.asyncio import AsyncSession
from src.db.database import get_db
from src.middlewares.minio_init import get_minio_client
from src.schemas.auth_user_schema import AuthUserUpdate
from src.schemas.user_schema import CreateUser, UserRead
from src.utils.auth import get_current_user, role_required
from .users_service import *


users_router = APIRouter()

@users_router.put("/update")
async def update_profile(data:AuthUserUpdate, current_user = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return await update_password(data.password, current_user.username, db)

@users_router.get("/me")
async def profile(current_user: dict = Depends(get_current_user), response_model=UserRead):
    return current_user

@users_router.post("/create")
async def create(
    form_data: CreateUser, 
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user),
    user = Depends(role_required(["ADMIN", "SUPERUSER"])) 
):
    return await service_create_token(data=form_data, role=current_user.role, db=db)


@users_router.get("/", response_model=list[UserRead])
async def get_all(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user),
    user = Depends(role_required(["ADMIN", "SUPERUSER"])),
    response_model=list[UserRead]
):
    return await get_users_service(db)

@users_router.get("/{user_id}", response_model=UserRead)
async def get_by_id(
    user_id: int, db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user),
    user = Depends(role_required(["ADMIN", "SUPERUSER"])),
    response_model=UserRead
):
    return await get_user_by_id_service(db, user_id)

@users_router.delete("/delete/{user_id}")
async def delete_user(
    user_id: int, db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user),
    user = Depends(role_required(["ADMIN", "SUPERUSER"]))
):
    return await delete_user_service(db, user_id)


