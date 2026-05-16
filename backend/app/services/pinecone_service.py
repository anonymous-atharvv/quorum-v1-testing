"""Quorum Pinecone Service — vector search for decision similarity."""

import logging
from typing import Any
from uuid import UUID

from app.core.config import get_settings

logger = logging.getLogger("quorum.pinecone_service")

settings = get_settings()


class PineconeService:
    """Manages vector index for semantic decision search."""

    def __init__(self):
        self._index: Any = None
        self._initialized = False

    def _ensure_index(self) -> Any:
        if self._initialized:
            return self._index
        if not settings.PINECONE_API_KEY:
            logger.warning("PINECONE_API_KEY not set, vector search unavailable")
            return None
        try:
            from pinecone import Pinecone, ServerlessSpec

            pc = Pinecone(api_key=settings.PINECONE_API_KEY)
            index_name = settings.PINECONE_INDEX
            if index_name not in pc.list_indexes().names():
                pc.create_index(
                    name=index_name,
                    dimension=1536,
                    metric="cosine",
                    spec=ServerlessSpec(cloud="aws", region="us-east-1"),
                )
            self._index = pc.Index(index_name)
            self._initialized = True
            logger.info("Pinecone index '%s' ready", index_name)
        except Exception as e:
            logger.error("Pinecone initialization failed: %s", e)
        return self._index

    async def upsert_decision(self, decision_id: UUID, embedding: list[float], metadata: dict) -> bool:
        index = self._ensure_index()
        if index is None:
            return False
        try:
            index.upsert(vectors=[(str(decision_id), embedding, metadata)])
            return True
        except Exception as e:
            logger.error("Pinecone upsert failed: %s", e)
            return False

    async def search_similar(self, embedding: list[float], top_k: int = 5) -> list[dict]:
        index = self._ensure_index()
        if index is None:
            return []
        try:
            result = index.query(vector=embedding, top_k=top_k, include_metadata=True)
            return [
                {
                    "id": m.id,
                    "score": m.score,
                    "metadata": m.metadata or {},
                }
                for m in result.matches
            ]
        except Exception as e:
            logger.error("Pinecone search failed: %s", e)
            return []

    async def delete_decision(self, decision_id: UUID) -> bool:
        index = self._ensure_index()
        if index is None:
            return False
        try:
            index.delete(ids=[str(decision_id)])
            return True
        except Exception as e:
            logger.error("Pinecone delete failed: %s", e)
            return False


pinecone_service = PineconeService()
