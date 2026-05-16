"""Quorum Prompt Versioning Service — manages active prompts and A/B experiments."""

import hashlib
import logging
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import PromptVersion

logger = logging.getLogger("quorum.prompt_service")

PROMPT_TYPES = [
    "survey_designer",
    "tension_analyst",
    "live_intelligence",
    "post_mortem",
    "pattern_detector",
]


class PromptService:
    """Fetches prompts by version, supports A/B traffic splitting."""

    async def get_active_prompt(self, db: AsyncSession, prompt_type: str, user_id: str | None = None) -> dict | None:
        """Get the active prompt for a type. If user_id is provided and an 
        experiment is active, may route to the experiment prompt.
        """
        if prompt_type not in PROMPT_TYPES:
            logger.warning("Unknown prompt type: %s", prompt_type)
            return None

        active = await self._get_active_version(db, prompt_type)
        if active is None:
            return None

        if user_id and active.experiment_traffic_pct and active.experiment_traffic_pct > 0:
            bucket = self._hash_user(user_id, prompt_type)
            if bucket < active.experiment_traffic_pct / 100.0:
                experiment = await self._get_experiment_version(db, prompt_type, active.version)
                if experiment:
                    return self._to_dict(experiment)

        return self._to_dict(active)

    async def get_prompt_by_version(self, db: AsyncSession, prompt_type: str, version: int) -> dict | None:
        result = await db.execute(
            select(PromptVersion).where(
                PromptVersion.prompt_type == prompt_type,
                PromptVersion.version == version,
            )
        )
        pv = result.scalar_one_or_none()
        return self._to_dict(pv) if pv else None

    async def create_prompt(self, db: AsyncSession, prompt_type: str, content: str, created_by: str) -> dict:
        latest = await self._get_latest_version(db, prompt_type)
        next_ver = (latest.version + 1) if latest else 1

        pv = PromptVersion(
            prompt_type=prompt_type,
            version=next_ver,
            content=content,
            is_active=False,
            created_by=created_by,
        )
        db.add(pv)
        await db.commit()
        await db.refresh(pv)
        return self._to_dict(pv)

    async def activate_version(self, db: AsyncSession, prompt_type: str, version: int) -> dict | None:
        result = await db.execute(
            select(PromptVersion).where(
                PromptVersion.prompt_type == prompt_type,
                PromptVersion.version == version,
            )
        )
        pv = result.scalar_one_or_none()
        if pv is None:
            return None

        old_active = await db.execute(
            select(PromptVersion).where(
                PromptVersion.prompt_type == prompt_type,
                PromptVersion.is_active == True,
            )
        )
        for old in old_active.scalars().all():
            old.is_active = False

        pv.is_active = True
        await db.commit()
        await db.refresh(pv)
        return self._to_dict(pv)

    async def set_experiment_pct(self, db: AsyncSession, prompt_type: str, version: int, pct: float) -> dict | None:
        result = await db.execute(
            select(PromptVersion).where(
                PromptVersion.prompt_type == prompt_type,
                PromptVersion.version == version,
            )
        )
        pv = result.scalar_one_or_none()
        if pv is None:
            return None
        pv.experiment_traffic_pct = min(max(pct, 0.0), 100.0)
        await db.commit()
        await db.refresh(pv)
        return self._to_dict(pv)

    async def _get_active_version(self, db: AsyncSession, prompt_type: str) -> Any | None:
        result = await db.execute(
            select(PromptVersion).where(
                PromptVersion.prompt_type == prompt_type,
                PromptVersion.is_active == True,
            )
        )
        return result.scalar_one_or_none()

    async def _get_experiment_version(self, db: AsyncSession, prompt_type: str, exclude_version: int) -> Any | None:
        result = await db.execute(
            select(PromptVersion).where(
                PromptVersion.prompt_type == prompt_type,
                PromptVersion.version > exclude_version,
                PromptVersion.is_active == False,
            )
            .order_by(PromptVersion.version.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def _get_latest_version(self, db: AsyncSession, prompt_type: str) -> Any | None:
        result = await db.execute(
            select(PromptVersion)
            .where(PromptVersion.prompt_type == prompt_type)
            .order_by(PromptVersion.version.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    def _hash_user(self, user_id: str, prompt_type: str) -> float:
        key = f"{user_id}:{prompt_type}"
        h = int(hashlib.sha256(key.encode()).hexdigest(), 16)
        return (h % 10000) / 10000.0

    def _to_dict(self, pv: Any) -> dict:
        return {
            "id": str(pv.id),
            "prompt_type": pv.prompt_type,
            "version": pv.version,
            "content": pv.content,
            "is_active": pv.is_active,
            "experiment_traffic_pct": pv.experiment_traffic_pct,
            "created_at": pv.created_at.isoformat() if hasattr(pv.created_at, "isoformat") else str(pv.created_at),
        }


prompt_service = PromptService()
