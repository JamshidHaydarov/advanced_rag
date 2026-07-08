import io
from fastapi import UploadFile
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_core.documents import Document
from langchain_qdrant import QdrantVectorStore
from langchain_experimental.text_splitter import SemanticChunker
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_ollama import OllamaEmbeddings

import pandas as pd
from openpyxl import load_workbook

from src.middlewares.convert_to_mk import convert_to_markdown, excel_to_chunks
import dotenv
import os

dotenv.load_dotenv()

# Используем ОДНУ модель везде
embeddings = OllamaEmbeddings(model="bge-m3")

QDRANT_URL = os.getenv("QDRANT_URL")
COLLECTION_NAME = "test"




# 1. Функция загрузки
async def load_text_file(file: UploadFile, filename:str, user, minio_client) -> list[Document]:
    if file.filename.lower().endswith((".xlsx", ".xlsm")):
        chunks = excel_to_chunks(minio_client=minio_client, object_name=filename)
        documents = []
        for chunk in chunks:
            doc = Document(
                page_content=chunk,  # Сам текст чанка
                metadata={
                    "source": file.filename,
                    "department_id": user.department_id,
                    "file_type": "markdown"
                }
            )
            documents.append(doc)
        return documents
    else:
        markdown_text = await convert_to_markdown(file)

        doc = Document(
            page_content=markdown_text,
            metadata={
                "source": file.filename,
                "department_id": user.department_id,
                "file_type": "markdown"
            }
        )
        documents = [doc]
        
        
        return documents


# 2. Исправленный сплиттер (используем ту же модель, что и для БД)
def split_documents(documents: list[Document]) -> list[Document]:
    # ВАЖНО: передаем тот же объект embeddings, что и для Qdrant
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    docs_small = text_splitter.split_documents(documents)
    
    # 2. Семантическое уточнение границ
    splitter = SemanticChunker(
        embeddings=embeddings,
        breakpoint_threshold_type="percentile",
        breakpoint_threshold_amount=95
    )
    
    return splitter.split_documents(docs_small)

# 3. Исправленная запись
def save_to_qdrant(split_docs: list[Document], vector_store):
    ids = vector_store.add_documents(split_docs)
    
    print(f"Успешно сохранено {len(split_docs)} чанков в Qdrant!")
    
    return ids


async def main(file:UploadFile, filename, user, minio_client, vector_store):
    docs = await load_text_file(file=file, filename=filename, user=user, minio_client=minio_client)
    if filename.rsplit(".", 1)[1] in ["xlsx", "xlsm"]:
        return save_to_qdrant(docs, vector_store=vector_store)
    else:
        chunks = split_documents(docs)
        return save_to_qdrant(chunks, vector_store=vector_store)
