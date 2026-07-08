from fastapi import APIRouter

from src.modules.rag.output.rag_output_router import rag_output_router


rag_router = APIRouter()


rag_router.include_router(rag_output_router, tags=['RAG OUTPUT'])