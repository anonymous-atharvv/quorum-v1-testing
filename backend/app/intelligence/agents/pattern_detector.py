"""Quorum Pattern Detector — weekly batch job analyzing decision history."""

import json
import logging
import math
from collections import defaultdict
from datetime import datetime
from typing import Any

from pydantic import BaseModel

from app.core.config import get_settings
from app.intelligence.prompts import PATTERN_DETECTOR_PROMPT

logger = logging.getLogger(__name__)
settings = get_settings()


class DetectedPattern(BaseModel):
    pattern_id: str = ""
    name: str = ""
    description: str = ""
    evidence: str = ""
    sample_size: int = 0
    confidence: str = "medium"
    actionable_intervention: str = ""
    example_decision_ids: list[str] = []


class PatternList(BaseModel):
    patterns: list[DetectedPattern] = []


def wilson_ci(successes: int, trials: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson score confidence interval for a binomial proportion."""
    if trials == 0:
        return (0.0, 0.0)
    p = successes / trials
    denominator = 1 + z**2 / trials
    centre = (p + z**2 / (2 * trials)) / denominator
    margin = z * math.sqrt((p * (1 - p) + z**2 / (4 * trials)) / trials) / denominator
    return (max(0.0, centre - margin), min(1.0, centre + margin))


def group_by_day_of_week(decisions: list[dict]) -> dict[str, dict]:
    """Group decisions by day of week for temporal pattern analysis."""
    by_day: dict[str, list[float]] = defaultdict(list)
    for d in decisions:
        created = d.get("created_at")
        if created:
            if isinstance(created, str):
                created = datetime.fromisoformat(created)
            day = created.strftime("%A")
            outcomes = d.get("outcomes", [])
            for outcome in outcomes:
                verdict = outcome.get("outcome_verdict")
                score_map = {"correct": 1.0, "partially_correct": 0.5, "incorrect": 0.0}
                score = score_map.get(verdict)
                if score is not None:
                    by_day[day].append(score)
    result = {}
    for day, scores in by_day.items():
        n = len(scores)
        successes = sum(1 for s in scores if s >= 0.5)
        ci_lower, ci_upper = wilson_ci(successes, n)
        result[day] = {
            "n": n,
            "avg_accuracy": round(sum(scores) / n, 2),
            "ci_lower": round(ci_lower, 2),
            "ci_upper": round(ci_upper, 2),
        }
    return result


def compute_decision_statistics(decisions: list[dict]) -> dict:
    """Pre-compute statistical summary with temporal & confidence analysis."""
    stats: dict = {}

    by_domain: dict[str, list[float]] = defaultdict(list)
    for d in decisions:
        outcomes = d.get("outcomes", [])
        for outcome in outcomes:
            verdict = outcome.get("outcome_verdict")
            score_map = {"correct": 1.0, "partially_correct": 0.5, "incorrect": 0.0}
            score = score_map.get(verdict)
            if score is not None:
                by_domain[d.get("domain", "other")].append(score)

    stats["domain_accuracy"] = {}
    for domain, scores in by_domain.items():
        if len(scores) < 5:
            continue
        n = len(scores)
        successes = sum(1 for s in scores if s >= 0.5)
        ci_lower, ci_upper = wilson_ci(successes, n)
        stats["domain_accuracy"][domain] = {
            "accuracy": round(sum(scores) / n, 2),
            "n": n,
            "ci_lower": round(ci_lower, 2),
            "ci_upper": round(ci_upper, 2),
        }

    paired = []
    for d in decisions:
        confidence = d.get("team_confidence")
        outcomes = d.get("outcomes", [])
        for outcome in outcomes:
            verdict = outcome.get("outcome_verdict")
            score_map = {"correct": 1.0, "partially_correct": 0.5, "incorrect": 0.0}
            score = score_map.get(verdict)
            if confidence is not None and score is not None:
                paired.append((confidence, score))

    if len(paired) >= 10:
        avg_stated = sum(p[0] for p in paired) / len(paired)
        avg_actual = sum(p[1] for p in paired) / len(paired)
        stats["overconfidence_delta"] = round(avg_stated - avg_actual, 3)
        confidence_hits = sum(1 for p in paired if abs(p[0] - p[1]) < 0.2)
        stats["calibration_n"] = len(paired)
        stats["calibration_hits"] = confidence_hits
        ci_l, ci_u = wilson_ci(confidence_hits, len(paired))
        stats["calibration_ci"] = {"lower": round(ci_l, 2), "upper": round(ci_u, 2)}

    stats["temporal"] = group_by_day_of_week(decisions)

    assumption_failures = defaultdict(int)
    for d in decisions:
        for assumption in d.get("key_assumptions", []):
            outcomes = d.get("outcomes", [])
            if any(o.get("outcome_verdict") == "incorrect" for o in outcomes):
                assumption_failures[assumption] += 1
    if assumption_failures:
        sorted_failures = sorted(assumption_failures.items(), key=lambda x: -x[1])
        stats["assumption_failures"] = [
            {"assumption": a, "failure_count": c} for a, c in sorted_failures[:5]
        ]

    return stats


class PatternDetectorAgent:
    """Weekly background job — detects systematic decision-making patterns."""

    def __init__(self, llm_client: Any):
        self.llm_client = llm_client

    async def detect(
        self,
        decisions: list[dict],
        current_profile: dict | None,
    ) -> list[dict]:
        """Run pattern detection on decision history."""
        if len(decisions) < 5:
            logger.info("Insufficient decisions for pattern detection (< 5)")
            return []

        stats = compute_decision_statistics(decisions)

        prompt = PATTERN_DETECTOR_PROMPT.format(
            computed_stats=json.dumps(stats, indent=2),
            decision_history=json.dumps(decisions[:50], indent=2),
            current_profile=json.dumps(current_profile or {}, indent=2),
        )

        try:
            result: PatternList = await self.llm_client.messages.create(
                model=settings.ANTHROPIC_MODEL,
                max_tokens=3000,
                messages=[{"role": "user", "content": prompt}],
                response_model=PatternList,
            )
            return [p.model_dump() for p in result.patterns]
        except Exception as e:
            logger.error(f"Pattern detection failed: {e}")
            return []
