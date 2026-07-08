from sqlalchemy import select

from src.models.models import File
from sqlalchemy.ext.asyncio import AsyncSession

async def save_file(filename:str, user_id:int, session:AsyncSession):
    new_file = File(
        name = filename,
        user_id = user_id
    )
    session.add(new_file)
    await session.commit()
    await session.refresh(new_file)
    return new_file


async def get_file_by_id(file_id: int, session: AsyncSession):
    result = await session.execute(select(File).where(File.id == file_id))
    return result.scalar_one_or_none()



async def get_all_files(session):
    result = await session.execute(select(File))
    return result.scalars().all()

async def delete_file_by_id(session: AsyncSession, file: File):
    if not file:
        return None
    
    await session.delete(file)
    await session.commit()
    
    return file
