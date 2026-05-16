"""Quorum Embedding Service — OpenAI embeddings for semantic search."""

import logging
from typing import Any

from app.core.config import get_settings

logger = logging.getLogger("quorum.embedding_service")

settings = get_settings()


class EmbeddingService:
    """Generates text embeddings via OpenAI API."""

    def __init__(self):
        self._client: Any = None
        self._model = settings.OPENAI_EMBEDDING_MODEL

    def _get_client(self) -> Any:
        if self._client is not None:
            return self._client
        if not settings.OPENAI_API_KEY:
            logger.warning("OPENAI_API_KEY not set, embeddings unavailable")
            return None
        from openai import AsyncOpenAI
        self._client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        return self._client

    async def embed(self, texts: list[str]) -> list[list[float]]:
        client = self._get_client()
        if client is None:
            return [[0.0] * 1536 for _ in texts]
        try:
            resp = await client.embeddings.create(model=self._model, input=texts)
            return [item.embedding for item in resp.data]
        except Exception as e:
            logger.error("Embedding generation failed: %s", e)
            return [[0.0] * 1536 for _ in texts]

    async def embed_one(self, text: str) -> list[float]:
        results = await self.embed([text])
        return results[0] if results else [0.0] * 1536


embedding_service = EmbeddingService()
