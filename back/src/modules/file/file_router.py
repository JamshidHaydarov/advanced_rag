from typing import List

from fastapi import APIRouter, Depends, UploadFile, File as FastAPIFile, HTTPException, status
from langchain_qdrant import QdrantVectorStore
from sqlalchemy.ext.asyncio import AsyncSession
from src.schemas.file_schema import FilesResponse
from src.utils.qdrant import get_vector_store
from src.db.database import get_db
from src.utils.auth import get_current_user, role_required
from src.middlewares.minio_init import Minio, get_minio_client
from src.modules.file import file_service  # Предполагается наличие сервисного слоя



files_router = APIRouter()



@files_router.post("/upload", response_model=FilesResponse, status_code=status.HTTP_201_CREATED)
async def upload(
    file: UploadFile = FastAPIFile(...),
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    minio: Minio = Depends(get_minio_client),
    vector_store: QdrantVectorStore = Depends(get_vector_store)
):
    return await file_service.upload_file(file, db, minio, current_user, vector_store=vector_store)



@files_router.get("/{file_id}", response_model=FilesResponse)
async def get_file_metadata(
    file_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
    user=Depends(role_required(['ADMIN']))
):
    return await file_service.get_file(file_id, db, current_user)



@files_router.delete("/{file_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_file(
    file_id: int,
    db: AsyncSession = Depends(get_db),
    minio: Minio = Depends(get_minio_client),
    current_user=Depends(get_current_user),
    user=Depends(role_required(['ADMIN']))
):
    return await file_service.delete_file(file_id, db, minio, current_user)



@files_router.get("/", response_model=List[FilesResponse])
async def download_file(
    db: AsyncSession = Depends(get_db),
    minio: Minio = Depends(get_minio_client),
    current_user=Depends(get_current_user),
    user=Depends(role_required(['ADMIN']))
):
    return await file_service.get_all(db)