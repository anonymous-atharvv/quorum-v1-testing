"""Quorum Intelligence Router — group intelligence profile, patterns, calibration."""

import logging
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.auth import CurrentUser, get_current_user, get_db_with_rls
from app.core.exceptions import NotFoundError
from app.models.models import Decision, DecisionOutcome, GroupIntelligenceProfile
from app.schemas.schemas import CalibrationBucket, CalibrationResponse, IntelligenceProfileResponse, PatternResponse

logger = logging.getLogger("quorum.intelligence")
router = APIRouter(prefix="/intelligence", tags=["intelligence"])


@router.get("/profile", response_model=IntelligenceProfileResponse)
async def get_intelligence_profile(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_with_rls),
):
    """Get the Group Intelligence Profile for this organization."""
    result = await db.execute(
        select(GroupIntelligenceProfile).where(
            GroupIntelligenceProfile.org_id == current_user.org_id
        )
    )
    profile = result.scalar_one_or_none()

    if not profile:
        return IntelligenceProfileResponse(
            overall_accuracy_score=None,
            confidence_calibration_score=None,
            total_decisions_tracked=0,
            decisions_with_outcomes=0,
            domain_accuracy={},
            identified_patterns=[],
            meeting_health={
                "avg_survey_response_rate": 0,
                "avg_speaking_time_gini": 0,
                "hippo_frequency_score": 0,
                "groupthink_frequency_score": 0,
            },
            last_updated=None,
        )

    return IntelligenceProfileResponse(
        overall_accuracy_score=profile.overall_accuracy_score,
        confidence_calibration_score=profile.confidence_calibration_score,
        total_decisions_tracked=profile.total_decisions_tracked,
        decisions_with_outcomes=profile.decisions_with_outcomes,
        domain_accuracy=profile.domain_accuracy or {},
        identified_patterns=profile.identified_patterns or [],
        meeting_health={
            "avg_survey_response_rate": profile.avg_survey_response_rate or 0,
            "avg_speaking_time_gini": profile.avg_speaking_time_gini or 0,
            "hippo_frequency_score": profile.hippo_frequency_score or 0,
            "groupthink_frequency_score": profile.groupthink_frequency_score or 0,
        },
        last_updated=profile.last_updated,
    )


@router.get("/patterns", response_model=list[PatternResponse])
async def get_patterns(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_with_rls),
):
    """Get all identified patterns for the organization."""
    result = await db.execute(
        select(GroupIntelligenceProfile).where(
            GroupIntelligenceProfile.org_id == current_user.org_id
        )
    )
    profile = result.scalar_one_or_none()
    if not profile or not profile.identified_patterns:
        return []

    return [
        PatternResponse(
            pattern_id=p.get("pattern_id", f"pat_{i}"),
            pattern_name=p.get("name", p.get("title", "Unknown")),
            description=p.get("description", ""),
            confidence=p.get("confidence", p.get("type", "low")),
            data_points=p.get("sample_size", p.get("data_points", 0)),
            severity=p.get("severity", 0.0),
            recommendation=p.get("actionable_intervention", p.get("recommendation", "")),
        )
        for i, p in enumerate(profile.identified_patterns)
    ]


@router.get("/domain/{domain}", response_model=dict)
async def get_domain_intelligence(
    domain: str,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_with_rls),
):
    """Get domain-specific intelligence."""
    from sqlalchemy import func as sa_func

    result = await db.execute(
        select(GroupIntelligenceProfile).where(
            GroupIntelligenceProfile.org_id == current_user.org_id
        )
    )
    profile = result.scalar_one_or_none()

    domain_acc = profile.domain_accuracy.get(domain, {}) if profile else {}
    if isinstance(domain_acc, (int, float)):
        domain_acc = {"accuracy": float(domain_acc), "decisions": 0, "trend": "stable"}

    outcomes_q = await db.execute(
        select(sa_func.count(DecisionOutcome.id))
        .join(Decision, Decision.id == DecisionOutcome.decision_id)
        .where(Decision.org_id == current_user.org_id, Decision.domain == domain)
    )
    decisions_tracked = outcomes_q.scalar() or 0

    return {
        "domain": domain,
        "accuracy_score": domain_acc.get("accuracy", 0),
        "trend": domain_acc.get("trend", "stable"),
        "decisions_tracked": domain_acc.get("decisions", decisions_tracked),
        "top_blind_spots": [],
        "recommended_questions_for_next_meeting": [],
    }


@router.get("/meetings/{meeting_id}/alerts")
async def get_pre_meeting_alerts(
    meeting_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_with_rls),
):
    """Get pre-meeting warnings based on group patterns."""
    from app.services.intelligence_service import intelligence_service
    return await intelligence_service.get_pre_meeting_alerts(current_user.org_id, meeting_id, db)


@router.get("/calibration", response_model=CalibrationResponse)
async def get_calibration(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_with_rls),
):
    """Get confidence calibration data."""
    from sqlalchemy import func as sa_func

    results = await db.execute(
        select(Decision.team_confidence, DecisionOutcome.prediction_accuracy_score)
        .join(DecisionOutcome, Decision.id == DecisionOutcome.decision_id)
        .where(
            Decision.org_id == current_user.org_id,
            Decision.team_confidence.isnot(None),
            DecisionOutcome.prediction_accuracy_score.isnot(None),
        )
    )
    rows = results.all()
    if not rows:
        return CalibrationResponse(
            calibration_curve=[],
            overconfidence_index=0.0,
            interpretation="Not enough outcome data to compute calibration.",
        )

    buckets = {
        "0.9-1.0": {"min": 0.9, "n": 0, "total_score": 0.0},
        "0.7-0.9": {"min": 0.7, "n": 0, "total_score": 0.0},
        "0.5-0.7": {"min": 0.5, "n": 0, "total_score": 0.0},
        "0.0-0.5": {"min": 0.0, "n": 0, "total_score": 0.0},
    }
    for stated, actual in rows:
        stated_f = float(stated)
        actual_f = float(actual)
        for key, bucket in buckets.items():
            if stated_f >= bucket["min"]:
                bucket["n"] += 1
                bucket["total_score"] += actual_f
                break

    overall_stated = sum(
        (float(row[0]) for row in rows)
    ) / len(rows)
    overall_actual = sum(
        (float(row[1]) for row in rows)
    ) / len(rows)
    overconfidence = round(overall_stated - overall_actual, 2)

    curve = [
        CalibrationBucket(
            stated_confidence_bucket=key,
            actual_accuracy=round(b["total_score"] / b["n"], 2) if b["n"] > 0 else 0.0,
            decisions=b["n"],
        )
        for key, b in buckets.items()
    ]

    interpretation = (
        f"This team is {'overconfident' if overconfidence > 0.05 else 'well-calibrated'}. "
        f"When stating {overall_stated:.0%} confidence, they are right "
        f"{overall_actual:.0%} of the time."
    )

    return CalibrationResponse(
        calibration_curve=[c for c in curve if c.decisions > 0],
        overconfidence_index=overconfidence,
        interpretation=interpretation,
    )


@router.get("/drift-check")
async def check_decisional_drift(
    text: str,
    limit: int = 3,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_with_rls),
):
    """Check for similar past decisions to prevent decisional drift."""
    from app.services.embedding_service import embedding_service
    from app.services.pinecone_service import pinecone_service

    emb = await embedding_service.embed_one(text)
    similar = await pinecone_service.search_similar(emb, top_k=limit)
    
    # Filter for older decisions (e.g., > 6 months) if needed, 
    # but for now return top matches.
    return {"similar_decisions": similar}


@router.post("/refresh", response_model=IntelligenceProfileResponse)
async def refresh_patterns(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_with_rls),
):
    """Trigger pattern detection and update the profile."""
    from sqlalchemy import func, select

    from app.core.security import utc_now
    from app.models.models import Decision, DecisionOutcome

    # Calculate stats from real data
    # 1. Total decisions
    decisions_q = await db.execute(
        select(func.count(Decision.id)).where(Decision.org_id == current_user.org_id)
    )
    total_decisions = decisions_q.scalar() or 0

    # 2. Decisions with outcomes
    outcomes_q = await db.execute(
        select(func.count(DecisionOutcome.id))
        .join(Decision, Decision.id == DecisionOutcome.decision_id)
        .where(Decision.org_id == current_user.org_id)
    )
    decisions_with_outcomes = outcomes_q.scalar() or 0

    # 3. Overall Accuracy (avg of prediction_accuracy_score)
    accuracy_q = await db.execute(
        select(func.avg(DecisionOutcome.prediction_accuracy_score))
        .join(Decision, Decision.id == DecisionOutcome.decision_id)
        .where(Decision.org_id == current_user.org_id)
    )
    avg_accuracy = accuracy_q.scalar() or 0

    # 4. Domain Accuracy
    domain_accuracy_q = await db.execute(
        select(Decision.domain, func.avg(DecisionOutcome.prediction_accuracy_score))
        .join(DecisionOutcome, Decision.id == DecisionOutcome.decision_id)
        .where(Decision.org_id == current_user.org_id)
        .group_by(Decision.domain)
    )
    domain_accuracy = {
        domain: round(float(acc) * 100, 1)
        for domain, acc in domain_accuracy_q.all()
        if acc is not None
    }

    # Update or create profile
    result = await db.execute(
        select(GroupIntelligenceProfile).where(
            GroupIntelligenceProfile.org_id == current_user.org_id
        )
    )
    profile = result.scalar_one_or_none()

    if not profile:
        profile = GroupIntelligenceProfile(org_id=current_user.org_id)
        db.add(profile)
        await db.flush()

    profile.total_decisions_tracked = total_decisions
    profile.decisions_with_outcomes = decisions_with_outcomes
    profile.overall_accuracy_score = round(float(avg_accuracy) * 100, 1) if avg_accuracy else None
    profile.domain_accuracy = domain_accuracy

    if total_decisions >= 5:
        try:
            from app.intelligence.agents.factory import AgentFactory
            from app.core.security import utc_now as security_utc_now

            decisions_result = await db.execute(
                select(Decision)
                .options(selectinload(Decision.outcomes))
                .where(Decision.org_id == current_user.org_id)
            )
            all_decisions = decisions_result.scalars().all()
            decisions_data = [
                {
                    "id": str(d.id),
                    "title": d.title,
                    "domain": d.domain,
                    "team_confidence": d.team_confidence,
                    "outcomes": [
                        {
                            "outcome_verdict": o.outcome_verdict,
                            "prediction_accuracy_score": o.prediction_accuracy_score,
                        }
                        for o in (d.outcomes or [])
                    ],
                }
                for d in all_decisions
            ]
            agent = AgentFactory.get_pattern_detector()
            patterns = await agent.detect(decisions_data, profile.identified_patterns)
            if patterns:
                profile.identified_patterns = patterns
        except Exception as e:
            logger.error("AI pattern detection failed: %s", e)
    elif total_decisions > 0:
        profile.identified_patterns = [
            {
                "type": "insight",
                "title": f"Tracking {total_decisions} decisions",
                "description": "More decisions needed for pattern detection (minimum 5).",
            }
        ]

    profile.last_pattern_run_at = utc_now()
    profile.last_updated = utc_now()

    await db.commit()
    await db.refresh(profile)

    return await get_intelligence_profile(current_user, db)
