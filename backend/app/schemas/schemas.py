"""Quorum Pydantic Schemas — request/response validation matching API spec."""

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field

# ════════════════════════════════════════════════════════════════
# BASE SCHEMAS
# ════════════════════════════════════════════════════════════════


class PaginationMeta(BaseModel):
    cursor: str | None = None
    has_more: bool = False
    total: int = 0


class PaginatedResponse(BaseModel):
    data: list[Any]
    pagination: PaginationMeta


# ════════════════════════════════════════════════════════════════
# ORGANIZATION SCHEMAS
# ════════════════════════════════════════════════════════════════


class OrgSettings(BaseModel):
    recording_consent_enabled: bool = False
    slack_webhook_url: str | None = None
    ai_context: str = ""
    outcome_check_in_day: int = 0
    meeting_platforms: list[str] = Field(default_factory=lambda: ["zoom"])
    min_survey_response_rate: float = 0.5


class OrgResponse(BaseModel):
    model_config = {"from_attributes": True}
    id: UUID
    name: str
    domain: str | None
    plan: str
    seat_count: int
    seats_used: int = 0
    settings: OrgSettings
    created_at: datetime


class OrgUpdate(BaseModel):
    name: str | None = None
    settings: dict | None = None


# ════════════════════════════════════════════════════════════════
# USER SCHEMAS
# ════════════════════════════════════════════════════════════════


class UserResponse(BaseModel):
    model_config = {"from_attributes": True}
    id: UUID
    email: str
    display_name: str | None
    role: str
    last_active_at: datetime | None
    created_at: datetime


class UserInvite(BaseModel):
    email: str
    role: Literal["admin", "facilitator", "member"] = "member"


# ════════════════════════════════════════════════════════════════
# MEETING SCHEMAS
# ════════════════════════════════════════════════════════════════


class AgendaItem(BaseModel):
    title: str
    description: str = ""
    duration_mins: int = 15
    type: str = "discussion"


class MeetingCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: str = ""
    scheduled_at: datetime
    duration_minutes: int = Field(default=60, ge=15, le=480)
    platform: str = "other"
    platform_meeting_id: str | None = None
    domain: str | None = None
    tags: list[str] = Field(default_factory=list)
    agenda_items: list[AgendaItem] = Field(default_factory=list)
    participant_emails: list[str] = Field(default_factory=list)


class MeetingUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    scheduled_at: datetime | None = None
    duration_minutes: int | None = None
    agenda_items: list[AgendaItem] | None = None
    tags: list[str] | None = None


class MeetingResponse(BaseModel):
    model_config = {"from_attributes": True}
    id: UUID
    title: str
    description: str | None
    scheduled_at: datetime
    duration_minutes: int
    platform: str
    status: str
    domain: str | None
    tags: list[str]
    agenda_items: list[dict] = []
    survey_participant_count: int
    survey_response_count: int
    survey_response_rate: float = 0.0
    generated_questions: list[dict] | None = None
    tension_map: dict | None = None
    facilitator_brief: str | None = None
    tension_map_generated_at: datetime | None = None
    live_session: dict | None = None
    created_at: datetime
    updated_at: datetime


class MeetingListItem(BaseModel):
    model_config = {"from_attributes": True}
    id: UUID
    title: str
    scheduled_at: datetime
    duration_minutes: int
    status: str
    platform: str
    survey_response_count: int
    survey_participant_count: int
    domain: str | None


# ════════════════════════════════════════════════════════════════
# SURVEY SCHEMAS
# ════════════════════════════════════════════════════════════════


class SurveyQuestion(BaseModel):
    id: str
    text: str
    type: Literal["scale_1_10", "multiple_choice", "open_text", "ranked_choice"]
    options: list[str] | None = None
    include_confidence_rating: bool = True
    rationale: str = ""
    tension_hypothesis: str = ""


class SurveyDesignerOutput(BaseModel):
    questions: list[SurveyQuestion]
    design_rationale: str = ""
    watch_for: list[str] = []


class SurveyGenerateResponse(BaseModel):
    job_id: UUID
    status: str = "processing"
    estimated_seconds: int = 8


class SurveyResponseItem(BaseModel):
    question_id: str
    answer: str | int | list[str]
    confidence: int | None = Field(default=None, ge=1, le=10)


class SurveySubmit(BaseModel):
    token: str
    responses: list[SurveyResponseItem]


class SurveySubmitResponse(BaseModel):
    submitted: bool = True
    can_update_until: datetime | None = None


class SurveyStatusResponse(BaseModel):
    response_count: int
    participant_count: int
    response_rate: float
    deadline: datetime | None
    meets_threshold: bool


# ════════════════════════════════════════════════════════════════
# TENSION MAP SCHEMAS
# ════════════════════════════════════════════════════════════════


class ConsensusArea(BaseModel):
    topic: str
    agreement_score: float
    summary: str
    confidence_average: float
    caveat: str | None = None


class TensionArea(BaseModel):
    topic: str
    tension_score: float
    summary: str
    perspective_a: str
    perspective_b: str
    perspective_c: str | None = None
    why_this_matters: str
    recommended_question: str


class TensionMapOutput(BaseModel):
    consensus_areas: list[ConsensusArea]
    tension_areas: list[TensionArea]
    missing_from_conversation: list[str] = []
    facilitator_opening_question: str = ""
    watch_list: list[str] = []
    confidence: float = 0.0
    confidence_caveat: str | None = None


# ════════════════════════════════════════════════════════════════
# DECISION SCHEMAS
# ════════════════════════════════════════════════════════════════


class OptionConsidered(BaseModel):
    option: str
    rationale: str = ""
    pros: list[str] = []
    cons: list[str] = []
    was_chosen: bool = False


class KeyAssumption(BaseModel):
    assumption: str
    confidence: float = 0.5
    how_to_verify: str = ""
    check_in_question: str = ""


class DecisionCreate(BaseModel):
    meeting_id: UUID | None = None
    title: str = Field(..., min_length=1, max_length=300)
    description: str
    domain: str = "other"
    decision_type: str = "other"
    options_considered: list[OptionConsidered] = []
    key_assumptions: list[KeyAssumption] = []
    team_confidence: float | None = Field(default=None, ge=0.0, le=1.0)


class DecisionResponse(BaseModel):
    model_config = {"from_attributes": True}
    id: UUID
    meeting_id: UUID | None = None
    title: str
    description: str
    domain: str
    decision_type: str
    team_confidence: float | None
    options_considered: list[dict]
    key_assumptions: list[dict]
    dissenting_views: list[Any]
    post_mortem_status: str
    post_mortem_notes: str | None = None
    check_in_30d_at: datetime | None
    check_in_90d_at: datetime | None
    check_in_180d_at: datetime | None
    outcomes: list[dict] = Field(default_factory=list)
    created_at: datetime


class OutcomeCreate(BaseModel):
    check_in_period: Literal["30d", "90d", "180d", "adhoc"]
    outcome_verdict: Literal[
        "correct",
        "partially_correct",
        "incorrect",
        "too_early_to_tell",
        "decision_no_longer_relevant",
    ]
    outcome_description: str
    what_we_got_right: str | None = None
    what_we_missed: str | None = None
    key_assumptions_that_failed: list[str] = Field(default_factory=list)
    lessons_learned: str | None = None


class DecisionUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    domain: str | None = None
    decision_type: str | None = None
    options_considered: list[OptionConsidered] | None = None
    key_assumptions: list[KeyAssumption] | None = None
    team_confidence: float | None = None


class PostMortemSubmit(BaseModel):
    notes: str
    status: Literal["completed", "skipped"] = "completed"


# ════════════════════════════════════════════════════════════════
# LIVE SESSION SCHEMAS
# ════════════════════════════════════════════════════════════════


class SessionStartResponse(BaseModel):
    session_id: UUID
    started_at: datetime
    websocket_url: str


class SessionSummaryResponse(BaseModel):
    session_id: UUID
    duration_minutes: int
    speaking_distribution: list[dict]
    alerts_delivered: list[dict]
    decisions_marked: int


# ════════════════════════════════════════════════════════════════
# INTELLIGENCE SCHEMAS
# ════════════════════════════════════════════════════════════════


class IntelligenceProfileResponse(BaseModel):
    overall_accuracy_score: float | None
    confidence_calibration_score: float | None
    total_decisions_tracked: int
    decisions_with_outcomes: int
    domain_accuracy: dict
    identified_patterns: list[dict]
    meeting_health: dict
    last_updated: datetime | None
    model_config = {"from_attributes": True}


class PatternResponse(BaseModel):
    pattern_id: str
    pattern_name: str
    description: str
    confidence: str
    data_points: int
    severity: float
    recommendation: str


class CalibrationBucket(BaseModel):
    stated_confidence_bucket: str
    actual_accuracy: float
    decisions: int


class CalibrationResponse(BaseModel):
    calibration_curve: list[CalibrationBucket]
    overconfidence_index: float
    interpretation: str
