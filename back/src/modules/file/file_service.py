import uuid

from fastapi import HTTPException, UploadFile
from src.modules.file.file_repo import *
from src.middlewares.minio_init import Minio
from sqlalchemy.ext.asyncio import AsyncSession
from src.modules.rag.input.rag_input_service import main
import dotenv
import os

dotenv.load_dotenv()

BUCKET_NAME = os.getenv("BUCKET_NAME")


async def upload_file(file:UploadFile, session: AsyncSession, minio_client: Minio, user, vector_store): # Добавили аргумент
    if not file.filename:
        raise HTTPException(status_code=400, detail="File nomi mavjud emas")

    filename = f"{uuid.uuid4()}_{file.filename}"

    # Теперь используем переданный minio_client
    if not minio_client.bucket_exists(BUCKET_NAME):
        minio_client.make_bucket(BUCKET_NAME)
    
    minio_client.put_object(
        BUCKET_NAME,
        filename,
        file.file,
        length=-1,
        part_size=10*1024*1024,
        content_type=file.content_type
    )

    await main(file=file, filename=filename, user=user, minio_client=minio_client, vector_store=vector_store)
        
    return await save_file(filename=filename, user_id=user.id, session=session)



async def get_file(file_id: int, session: AsyncSession, user):
    file = await get_file_by_id(file_id, session)    
    if not file:
        raise HTTPException(status_code=404, detail="File not found")
    return file 



async def delete_file(file_id: int, session: AsyncSession, minio_client, user):
    file = await get_file_by_id(file_id, session)    
    try:
        minio_client.remove_object(BUCKET_NAME, file.name)
        await delete_file_by_id(file=file, session=session)
    except Exception as e:
        raise HTTPException(status_code=500, detail="Ошибка удаления из хранилища")
    
    return file


async def get_all(session:AsyncSession):
    files = await get_all_files(session)
    return files