import hashlib
import os
from functools import lru_cache
from threading import Lock
from typing import List

from FlagEmbedding import BGEM3FlagModel
from langchain_core.embeddings import Embeddings
from langchain_qdrant import QdrantVectorStore, RetrievalMode, SparseEmbeddings
from langchain_qdrant.sparse_embeddings import SparseVector
from qdrant_client import QdrantClient
from qdrant_client.http import models

COLLECTION_NAME = os.getenv("COLLECTION_NAME", "test")

# Держим последние N уникальных запросов, чтобы кэш не рос бесконечно
# при высоком трафике. Для батчей документов (индексация) кэш не используется.
_CACHE_MAX_SIZE = 128


@lru_cache()
def get_qdrant_client() -> QdrantClient:
    return QdrantClient(url=os.getenv("QDRANT_URL"), prefer_grpc=True)


@lru_cache()
def get_bge_m3_model() -> BGEM3FlagModel:
    # use_fp16=True даёт заметное ускорение на GPU почти без потери качества.
    # На CPU эффект слабее/непредсказуем — если модель крутится на CPU,
    # можно вернуть False и вместо этого смотреть в сторону batch_size/ONNX.
    return BGEM3FlagModel("BAAI/bge-m3", use_fp16=False)


class BGEM3SharedEncoder:
    """
    Считает dense + sparse за ОДИН forward pass модели (bge-m3 умеет отдавать
    оба представления сразу) и кэширует результат по хэшу батча текстов.

    Без этого QdrantVectorStore в режиме HYBRID дважды прогонял бы один и тот
    же текст запроса через модель: один раз для dense-обёртки, один раз для
    sparse-обёртки — это и была основная причина просадки в 2х по времени.
    """

    def __init__(self, model: BGEM3FlagModel):
        self.model = model
        self._cache: "dict[str, dict]" = {}
        self._cache_order: List[str] = []
        self._lock = Lock()

    def _key(self, texts: List[str]) -> str:
        return hashlib.md5("||".join(texts).encode("utf-8")).hexdigest()

    def encode(self, texts: List[str]) -> dict:
        key = self._key(texts)

        with self._lock:
            cached = self._cache.get(key)
            if cached is not None:
                return cached

        output = self.model.encode(
            texts,
            return_dense=True,
            return_sparse=True,
            return_colbert_vecs=False,
        )

        with self._lock:
            self._cache[key] = output
            self._cache_order.append(key)
            if len(self._cache_order) > _CACHE_MAX_SIZE:
                oldest = self._cache_order.pop(0)
                self._cache.pop(oldest, None)

        return output


@lru_cache()
def get_shared_encoder() -> BGEM3SharedEncoder:
    return BGEM3SharedEncoder(get_bge_m3_model())


class BGEM3DenseEmbeddings(Embeddings):
    """Dense-режим bge-m3 под интерфейс langchain Embeddings."""

    def __init__(self, shared: BGEM3SharedEncoder):
        self.shared = shared

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        output = self.shared.encode(texts)
        return output["dense_vecs"].tolist()

    def embed_query(self, text: str) -> List[float]:
        return self.embed_documents([text])[0]


class BGEM3SparseEmbeddings(SparseEmbeddings):
    """Sparse-режим (learned BM25-like) bge-m3 под интерфейс langchain_qdrant SparseEmbeddings."""

    def __init__(self, shared: BGEM3SharedEncoder):
        self.shared = shared

    def _to_sparse_vector(self, lexical_weights: dict) -> SparseVector:
        # lexical_weights: {"1234": 0.53, "5678": 0.21, ...} — token_id -> вес
        indices = [int(token_id) for token_id in lexical_weights.keys()]
        values = list(lexical_weights.values())
        return SparseVector(indices=indices, values=values)

    def embed_documents(self, texts: List[str]) -> List[SparseVector]:
        output = self.shared.encode(texts)
        return [self._to_sparse_vector(w) for w in output["lexical_weights"]]

    def embed_query(self, text: str) -> SparseVector:
        return self.embed_documents([text])[0]


@lru_cache()
def get_embeddings() -> BGEM3DenseEmbeddings:
    return BGEM3DenseEmbeddings(get_shared_encoder())


@lru_cache()
def get_sparse_embeddings() -> BGEM3SparseEmbeddings:
    return BGEM3SparseEmbeddings(get_shared_encoder())


def get_vector_store() -> QdrantVectorStore:
    client = get_qdrant_client()
    embeddings = get_embeddings()
    sparse_embeddings = get_sparse_embeddings()

    if not client.collection_exists(COLLECTION_NAME):
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config={
                "dense": models.VectorParams(
                    size=1024,
                    distance=models.Distance.COSINE,
                )
            },
            sparse_vectors_config={
                "sparse": models.SparseVectorParams(
                    index=models.SparseIndexParams(on_disk=False)
                )
            },
            hnsw_config=models.HnswConfigDiff(
                m=16,
                ef_construct=100,
            ),
        )

    return QdrantVectorStore(
        client=client,
        collection_name=COLLECTION_NAME,
        embedding=embeddings,
        sparse_embedding=sparse_embeddings,
        retrieval_mode=RetrievalMode.HYBRID,
        vector_name="dense",
        sparse_vector_name="sparse",
    )