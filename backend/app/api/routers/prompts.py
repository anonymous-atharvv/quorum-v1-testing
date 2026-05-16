"""Quorum Prompt Versioning Router — manage prompt experiments and versions."""

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import CurrentUser, get_current_user, get_db_with_rls, require_role
from app.services.prompt_service import PROMPT_TYPES, prompt_service

logger = logging.getLogger("quorum.routers.prompts")
router = APIRouter(prefix="/prompts", tags=["prompts"])


class PromptCreateRequest(BaseModel):
    prompt_type: str
    content: str


class ActivateRequest(BaseModel):
    prompt_type: str
    version: int


class ExperimentRequest(BaseModel):
    prompt_type: str
    version: int
    traffic_pct: float


@router.get("/types")
async def list_prompt_types():
    return {"types": PROMPT_TYPES}


@router.get("/{prompt_type}/active")
async def get_active_prompt(
    prompt_type: str,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_with_rls),
):
    result = await prompt_service.get_active_prompt(db, prompt_type, str(current_user.user_id))
    if result is None:
        raise HTTPException(status_code=404, detail=f"No active prompt for type '{prompt_type}'")
    return result


@router.get("/{prompt_type}/versions")
async def list_prompt_versions(
    prompt_type: str,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_with_rls),
):
    from sqlalchemy import select
    from app.models.models import PromptVersion

    result = await db.execute(
        select(PromptVersion)
        .where(PromptVersion.prompt_type == prompt_type)
        .order_by(PromptVersion.version.desc())
    )
    versions = result.scalars().all()
    return {
        "data": [
            {
                "id": str(v.id),
                "version": v.version,
                "is_active": v.is_active,
                "experiment_traffic_pct": v.experiment_traffic_pct,
                "created_at": v.created_at.isoformat() if hasattr(v.created_at, "isoformat") else str(v.created_at),
            }
            for v in versions
        ]
    }


@router.post("", status_code=201)
async def create_prompt_version(
    data: PromptCreateRequest,
    current_user: CurrentUser = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db_with_rls),
):
    if data.prompt_type not in PROMPT_TYPES:
        raise HTTPException(status_code=400, detail=f"Invalid prompt type. Must be one of: {PROMPT_TYPES}")
    result = await prompt_service.create_prompt(db, data.prompt_type, data.content, str(current_user.user_id))
    return result


@router.post("/activate")
async def activate_prompt_version(
    data: ActivateRequest,
    current_user: CurrentUser = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db_with_rls),
):
    result = await prompt_service.activate_version(db, data.prompt_type, data.version)
    if result is None:
        raise HTTPException(status_code=404, detail="Prompt version not found")
    return result


@router.post("/experiment")
async def set_experiment_traffic(
    data: ExperimentRequest,
    current_user: CurrentUser = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db_with_rls),
):
    result = await prompt_service.set_experiment_pct(db, data.prompt_type, data.version, data.traffic_pct)
    if result is None:
        raise HTTPException(status_code=404, detail="Prompt version not found")
    return result
