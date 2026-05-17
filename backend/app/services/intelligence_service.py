import logging
import numpy as np
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import Decision, DecisionOutcome, GroupIntelligenceProfile, LiveMeetingSession

logger = logging.getLogger(__name__)


def calculate_gini(values: list[float]) -> float:
    """Calculate the Gini coefficient of a list of values."""
    if not values:
        return 0.0
    array = np.array(values, dtype=float)
    if np.amin(array) < 0:
        array -= np.amin(array)  # Values must be non-negative
    array += 0.0000001  # Add small epsilon to avoid division by zero
    array = np.sort(array)
    index = np.arange(1, array.shape[0] + 1)
    n = array.shape[0]
    return (np.sum((2 * index - n - 1) * array)) / (n * np.sum(array))


class IntelligenceService:
    async def get_profile(self, org_id: UUID, db: AsyncSession) -> GroupIntelligenceProfile | None:
        result = await db.execute(
            select(GroupIntelligenceProfile).where(GroupIntelligenceProfile.org_id == org_id)
        )
        return result.scalar_one_or_none()

    async def refresh_profile(self, org_id: UUID, db: AsyncSession) -> GroupIntelligenceProfile:
        result = await db.execute(
            select(GroupIntelligenceProfile).where(GroupIntelligenceProfile.org_id == org_id)
        )
        profile = result.scalar_one_or_none()
        if not profile:
            profile = GroupIntelligenceProfile(org_id=org_id)
            db.add(profile)

        from app.core.security import utc_now

        # 1. Basic Stats
        decisions_q = await db.execute(
            select(func.count(Decision.id)).where(Decision.org_id == org_id)
        )
        total = decisions_q.scalar() or 0

        outcomes_q = await db.execute(
            select(func.count(DecisionOutcome.id))
            .join(Decision, Decision.id == DecisionOutcome.decision_id)
            .where(Decision.org_id == org_id)
        )
        outcomes_count = outcomes_q.scalar() or 0

        accuracy_q = await db.execute(
            select(func.avg(DecisionOutcome.prediction_accuracy_score))
            .join(Decision, Decision.id == DecisionOutcome.decision_id)
            .where(Decision.org_id == org_id)
        )
        avg_acc = accuracy_q.scalar() or 0

        # 2. Speaking Metrics (Gini)
        sessions_q = await db.execute(
            select(LiveMeetingSession.speaking_distribution)
            .join(Decision, Decision.meeting_id == LiveMeetingSession.meeting_id, isouter=True)
            .where(LiveMeetingSession.ended_at.isnot(None))
        )
        distributions = sessions_q.scalars().all()
        gini_scores = []
        for dist in distributions:
            if dist and isinstance(dist, dict):
                seconds = [float(s) for s in dist.values() if s > 0]
                if len(seconds) > 1:
                    gini_scores.append(calculate_gini(seconds))
        
        avg_gini = sum(gini_scores) / len(gini_scores) if gini_scores else 0.0

        profile.total_decisions_tracked = total
        profile.decisions_with_outcomes = outcomes_count
        profile.overall_accuracy_score = round(float(avg_acc) * 100, 1) if avg_acc else None
        profile.avg_speaking_time_gini = round(avg_gini, 3)
        profile.last_updated = utc_now()

        await db.commit()
        await db.refresh(profile)
        return profile

    async def get_patterns(self, org_id: UUID, db: AsyncSession) -> list[dict]:
        profile = await self.get_profile(org_id, db)
        if profile:
            return profile.identified_patterns or []
        return []

    async def get_calibration(self, org_id: UUID, db: AsyncSession) -> dict:
        result = await db.execute(
            select(Decision.team_confidence, DecisionOutcome.outcome_verdict)
            .join(DecisionOutcome, Decision.id == DecisionOutcome.decision_id)
            .where(Decision.org_id == org_id)
        )
        pairs = result.all()
        buckets = {}
        for confidence, verdict in pairs:
            if confidence is None:
                continue
            bucket = f"{int(confidence * 10) * 10}-{min(int(confidence * 10) * 10 + 10, 100)}%"
            score_map = {"correct": 1.0, "partially_correct": 0.5, "incorrect": 0.0}
            score = score_map.get(verdict, 0.5) if isinstance(verdict, str) else 0.5
            if bucket not in buckets:
                buckets[bucket] = {"total": 0, "accuracy_sum": 0.0}
            buckets[bucket]["total"] += 1
            buckets[bucket]["accuracy_sum"] += score

        curve = [
            {
                "stated_confidence_bucket": bucket,
                "actual_accuracy": round(data["accuracy_sum"] / data["total"], 2),
                "decisions": data["total"],
            }
            for bucket, data in sorted(buckets.items())
        ]

        overconfidence_index = 0.0
        if pairs:
            valid = [(c, v) for c, v in pairs if c is not None]
            if valid:
                avg_stated = sum(c for c, _ in valid) / len(valid)
                score_map = {"correct": 1.0, "partially_correct": 0.5, "incorrect": 0.0}
                avg_actual = sum(
                    score_map.get(v, 0.5) if isinstance(v, str) else 0.5 for _, v in valid
                ) / len(valid)
                overconfidence_index = round(avg_stated - avg_actual, 3)

        return {
            "calibration_curve": curve,
            "overconfidence_index": overconfidence_index,
            "interpretation": (
                "Your team tends to be overconfident"
                if overconfidence_index > 0.1
                else "Your team's confidence is well-calibrated"
            ),
        }

    async def get_domain_intelligence(self, org_id: UUID, domain: str, db: AsyncSession) -> dict:
        """Get domain-specific intelligence (e.g., engineering, product)."""
        result = await db.execute(
            select(GroupIntelligenceProfile).where(GroupIntelligenceProfile.org_id == org_id)
        )
        profile = result.scalar_one_or_none()

        domain_acc = profile.domain_accuracy.get(domain, None) if profile and profile.domain_accuracy else None

        if domain_acc is None:
            accuracy_q = await db.execute(
                select(func.avg(DecisionOutcome.prediction_accuracy_score))
                .join(Decision, Decision.id == DecisionOutcome.decision_id)
                .where(Decision.org_id == org_id, Decision.domain == domain)
            )
            avg_acc = accuracy_q.scalar()
            if avg_acc is not None:
                domain_acc = round(float(avg_acc) * 100, 1)

        outcomes_q = await db.execute(
            select(func.count(DecisionOutcome.id))
            .join(Decision, Decision.id == DecisionOutcome.decision_id)
            .where(Decision.org_id == org_id, Decision.domain == domain)
        )
        decisions_tracked = outcomes_q.scalar() or 0

        return {
            "domain": domain,
            "decision_count": decisions_tracked,
            "average_accuracy": domain_acc,
        }

    async def get_pre_meeting_alerts(self, org_id: UUID, meeting_id: UUID, db: AsyncSession) -> list[dict]:
        """Get warnings for an upcoming meeting based on org-level patterns."""
        profile = await self.get_profile(org_id, db)
        if not profile or not profile.identified_patterns:
            return []

        alerts = []
        for pattern in profile.identified_patterns:
            name = pattern.get("name", "").lower()
            if "hippo" in name or "anchor" in name:
                alerts.append({
                    "type": "pattern_warning",
                    "title": f"Pattern Detected: {pattern.get('name')}",
                    "message": pattern.get("description", ""),
                    "intervention": pattern.get("actionable_intervention", "Start with anonymous input.")
                })
            elif "groupthink" in name:
                alerts.append({
                    "type": "pattern_warning",
                    "title": f"Pattern Detected: {pattern.get('name')}",
                    "message": pattern.get("description", ""),
                    "intervention": "Encourage dissenting views early in the discussion."
                })

        return alerts


intelligence_service = IntelligenceService()
