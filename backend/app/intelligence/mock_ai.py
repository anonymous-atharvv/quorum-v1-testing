"""Quorum Mock AI — provides realistic fallbacks for AI agents in development."""

import uuid

from app.schemas.schemas import (
    ConsensusArea,
    SurveyDesignerOutput,
    SurveyQuestion,
    TensionArea,
    TensionMapOutput,
)


class MockAI:
    @staticmethod
    async def generate_survey(meeting_title: str, meeting_description: str) -> SurveyDesignerOutput:
        return SurveyDesignerOutput(
            questions=[
                SurveyQuestion(
                    id=str(uuid.uuid4()),
                    text=f"How confident are you that the current plan for '{meeting_title}' addresses our primary bottleneck?",
                    type="scale_1_10",
                    include_confidence_rating=True,
                    rationale="Check for surface alignment vs real confidence",
                    tension_hypothesis="Participants may agree on the plan but doubt its effectiveness.",
                ),
                SurveyQuestion(
                    id=str(uuid.uuid4()),
                    text="What is the one thing you're worried nobody will say during this meeting?",
                    type="open_text",
                    include_confidence_rating=False,
                    rationale="Surface hidden reservations",
                    tension_hypothesis="Social pressure might suppress critical dissent.",
                ),
                SurveyQuestion(
                    id=str(uuid.uuid4()),
                    text="Which of these priorities is MOST likely to slip if we hit a resource constraint?",
                    type="multiple_choice",
                    options=["Engineering capacity", "Timeline", "Feature scope", "Budget"],
                    include_confidence_rating=True,
                    rationale="Force trade-off thinking",
                    tension_hypothesis="Ambiguity in priorities often masks disagreement on trade-offs.",
                ),
                SurveyQuestion(
                    id=str(uuid.uuid4()),
                    text="What would need to be true for you to change your mind about the proposed direction?",
                    type="open_text",
                    include_confidence_rating=False,
                    rationale="Test for falsifiability",
                    tension_hypothesis="Ideological commitment vs data-driven decision making.",
                ),
            ],
            design_rationale="Focused on surfacing hidden resource concerns and testing the 'falsifiability' of current assumptions.",
            watch_for=[
                "Divergence between 'go' votes and confidence scores",
                "Contradictory views on resource prioritization",
            ],
        )

    @staticmethod
    async def generate_tension_map(responses: list) -> TensionMapOutput:
        return TensionMapOutput(
            consensus_areas=[
                ConsensusArea(
                    topic="Project Importance",
                    agreement_score=0.92,
                    summary="Total alignment that this initiative is the #1 priority for the quarter.",
                    confidence_average=8.5,
                )
            ],
            tension_areas=[
                TensionArea(
                    topic="Timeline Feasibility",
                    tension_score=0.78,
                    summary="While everyone agrees on the goal, the 'worried nobody will say' responses reveal deep skepticism about the 60-day launch target.",
                    perspective_a="Leadership assumes a linear development path.",
                    perspective_b="Engineering is worried about technical debt in the payment legacy system.",
                    why_this_matters="If we commit to customers and miss, the reputation damage is high.",
                    recommended_question="If we had to delay one non-core feature to hit the 60-day date, what would it be?",
                )
            ],
            missing_from_conversation=[
                "The impact on the Customer Support team during the transition period."
            ],
            facilitator_opening_question="I noticed that while we all agree this is the priority, our confidence in the timeline varies. Let's talk about the 60-day target — what's the biggest 'unspoken' risk?",
            watch_list=[
                "Engineering lead's body language when timeline is mentioned",
                "Marketing's assumption about launch-day stability",
            ],
            confidence=0.85,
        )

    @staticmethod
    async def generate_post_mortem(meeting_title: str) -> dict:
        return {
            "executive_summary": (
                f"The meeting for '{meeting_title}' resulted in a clear decision direction, "
                "with explicit concerns captured around timeline and delivery risks."
            ),
            "decisions": [
                {
                    "title": "Proceed with Payment Redesign Phase 1",
                    "description": "Commit to the architectural overhaul starting next month.",
                    "options_considered": ["Full overhaul", "Incremental patch", "Status quo"],
                    "rationale": "Long-term scalability outweighs short-term disruption risk.",
                    "key_assumptions": [
                        "Current legacy system cannot handle projected Q4 load",
                        "Key architects remain on project",
                    ],
                    "dissenting_views": "Concerns were raised about rollback complexity.",
                    "confidence_at_decision": 0.75,
                    "success_criteria": {
                        "30_days": "Schema migration complete and verified",
                        "90_days": "Parallel processing live with <1% error rate",
                        "180_days": "Old system decommissioned",
                    },
                }
            ],
            "process_observations": {
                "survey_participation": "88% (7/8 participants)",
                "warning_signs_detected": ["Engineering overconfidence", "Marketing optimism bias"],
                "what_went_well": "Timeline blind spots surfaced early.",
                "suggested_improvement": "Include a DevOps representative in next-phase planning.",
            },
            "open_questions": [
                "How will we handle multi-currency support in the new architecture?"
            ],
        }
