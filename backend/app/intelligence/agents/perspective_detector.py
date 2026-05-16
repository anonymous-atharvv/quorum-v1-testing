"""Quorum Perspective Detector — semantic comparison of tension map vs transcript."""

import json
import logging
from typing import Any

logger = logging.getLogger(__name__)


class PerspectiveDetectorAgent:
    """Detects missing perspectives by comparing tension map topics against transcript 
    using embedding similarity. Falls back to keyword matching when embeddings unavailable.
    """

    def __init__(self, llm_client: Any, embed_fn: Any | None = None):
        self.llm_client = llm_client
        self._embed_fn = embed_fn

    async def detect_missing(
        self,
        tension_areas: list[dict],
        transcript_text: str,
        elapsed_pct: float,
        alerts_delivered: int,
    ) -> dict | None:
        """Compare tension map topics against transcript. Returns alert dict if a 
        perspective is missing and time is running short.
        """
        if elapsed_pct < 0.55:
            return None
        if alerts_delivered >= 3:
            return None
        if not tension_areas:
            return None

        if self._embed_fn:
            return await self._detect_with_embeddings(tension_areas, transcript_text)
        return self._detect_with_keywords(tension_areas, transcript_text)

    def _detect_with_keywords(self, tension_areas: list[dict], transcript_text: str) -> dict | None:
        text_lower = transcript_text.lower()
        for tension in tension_areas:
            topic = tension.get("topic", "").lower()
            if topic and topic not in text_lower:
                return self._build_alert(tension)
        return None

    async def _detect_with_embeddings(
        self, tension_areas: list[dict], transcript_text: str
    ) -> dict | None:
        try:
            topic_texts = [
                f"{t.get('topic', '')} {t.get('summary', '')}" for t in tension_areas
            ]
            topic_embs = await self._embed_fn(topic_texts)
            transcript_emb = (await self._embed_fn([transcript_text]))[0]

            import numpy as np

            topic_vecs = np.array(topic_embs)
            trans_vec = np.array(transcript_emb)

            norms = np.linalg.norm(topic_vecs, axis=1) * np.linalg.norm(trans_vec)
            norms = np.where(norms == 0, 1, norms)
            similarities = np.dot(topic_vecs, trans_vec) / norms

            min_idx = int(np.argmin(similarities))
            if similarities[min_idx] < 0.65:
                return self._build_alert(tension_areas[min_idx])
        except Exception as e:
            logger.warning("Embedding-based detection failed, falling back to keywords: %s", e)
            return self._detect_with_keywords(tension_areas, transcript_text)
        return None

    def _build_alert(self, tension: dict) -> dict:
        return {
            "action": "intervene",
            "type": "missing_perspective",
            "urgency": "medium",
            "message": f"Pre-meeting data flagged a concern about '{tension.get('topic')}' — "
                       f"it hasn't come up yet.",
            "suggested_question": tension.get("recommended_question", ""),
            "reasoning": f"Tension area '{tension.get('topic')}' not detected in transcript",
        }
