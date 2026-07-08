
from fastapi import APIRouter
from src.modules.file.file_router import files_router
from src.modules.auth.auth_router import auth_router
from src.modules.department.departments_router import departments_router
from src.modules.user.users_router import users_router
from src.modules.rag.rag_router import rag_router

api_router = APIRouter()
api_router.include_router(auth_router, prefix="/auth", tags=["auth"])
api_router.include_router(users_router, prefix="/users", tags=["users"])
api_router.include_router(departments_router, prefix="/departments", tags=["departments"])
api_router.include_router(rag_router, prefix="/rag", tags=['rag'])
api_router.include_router(files_router, prefix="/files", tags=['files'])