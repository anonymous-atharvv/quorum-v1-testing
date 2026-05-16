"""Quorum SQLAlchemy Models — complete data layer matching 04_DATABASE_SCHEMA.md."""

import enum
from uuid import uuid4

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import relationship

from app.core.database import Base

# ════════════════════════════════════════════════════════════════
# ENUMS
# ════════════════════════════════════════════════════════════════


class OrgPlan(str, enum.Enum):
    STARTER = "starter"
    GROWTH = "growth"
    ENTERPRISE = "enterprise"


class UserRole(str, enum.Enum):
    ADMIN = "admin"
    FACILITATOR = "facilitator"
    MEMBER = "member"


class MeetingStatus(str, enum.Enum):
    DRAFT = "draft"
    SURVEY_OPEN = "survey_open"
    SURVEY_CLOSED = "survey_closed"
    LIVE = "live"
    ENDED = "ended"
    POST_MORTEM_PENDING = "post_mortem_pending"
    POST_MORTEM_DONE = "post_mortem_done"
    CANCELLED = "cancelled"


class MeetingPlatform(str, enum.Enum):
    ZOOM = "zoom"
    TEAMS = "teams"
    MEET = "meet"
    OTHER = "other"


class ParticipantRole(str, enum.Enum):
    FACILITATOR = "facilitator"
    PARTICIPANT = "participant"


class PostMortemStatus(str, enum.Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    SKIPPED = "skipped"


class DecisionType(str, enum.Enum):
    GO_NO_GO = "go_no_go"
    SELECTION = "selection"
    PRIORITIZATION = "prioritization"
    COMMITMENT = "commitment"
    STRATEGY = "strategy"
    PROCESS = "process"
    OTHER = "other"


class OutcomePeriod(str, enum.Enum):
    D30 = "30d"
    D90 = "90d"
    D180 = "180d"
    ADHOC = "adhoc"


class OutcomeVerdict(str, enum.Enum):
    CORRECT = "correct"
    PARTIALLY_CORRECT = "partially_correct"
    INCORRECT = "incorrect"
    TOO_EARLY = "too_early_to_tell"
    NOT_RELEVANT = "decision_no_longer_relevant"


class AlertType(str, enum.Enum):
    HIPPO = "hippo"
    GROUPTHINK = "groupthink"
    MISSING_PERSPECTIVE = "missing_perspective"
    ASSUMPTION_BLINDSPOT = "assumption_blindspot"
    MOMENTUM_TRAP = "momentum_trap"


class AlertUrgency(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


# ════════════════════════════════════════════════════════════════
# ORGANIZATIONS
# ════════════════════════════════════════════════════════════════


class Organization(Base):
    __tablename__ = "organizations"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    name = Column(String, nullable=False)
    domain = Column(String, nullable=True)
    plan = Column(Enum(OrgPlan), nullable=False, default=OrgPlan.STARTER)
    seat_count = Column(Integer, nullable=False, default=5)
    stripe_customer_id = Column(String, unique=True, nullable=True)
    stripe_sub_id = Column(String, unique=True, nullable=True)
    auth0_org_id = Column(String, unique=True, nullable=True)
    settings = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    # Relationships
    users = relationship("User", back_populates="organization", cascade="all, delete-orphan")
    meetings = relationship("Meeting", back_populates="organization", cascade="all, delete-orphan")
    decisions = relationship(
        "Decision", back_populates="organization", cascade="all, delete-orphan"
    )
    intelligence_profile = relationship(
        "GroupIntelligenceProfile", back_populates="organization", uselist=False
    )


# ════════════════════════════════════════════════════════════════
# USERS
# ════════════════════════════════════════════════════════════════


class User(Base):
    __tablename__ = "users"
    __table_args__ = (UniqueConstraint("org_id", "email"),)

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    org_id = Column(
        Uuid(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    auth0_id = Column(String, unique=True, nullable=False)
    email = Column(String, nullable=False)
    display_name = Column(String, nullable=True)
    role = Column(Enum(UserRole), nullable=False, default=UserRole.MEMBER)
    last_active_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    organization = relationship("Organization", back_populates="users")


# ════════════════════════════════════════════════════════════════
# API KEYS
# ════════════════════════════════════════════════════════════════


class APIKey(Base):
    __tablename__ = "api_keys"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    org_id = Column(
        Uuid(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    created_by = Column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False)
    name = Column(String, nullable=False)
    key_prefix = Column(String, nullable=False)
    key_hash = Column(String, unique=True, nullable=False)
    scopes = Column(JSON, nullable=False, default=list)
    last_used_at = Column(DateTime(timezone=True), nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    revoked_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())


# ════════════════════════════════════════════════════════════════
# MEETINGS
# ════════════════════════════════════════════════════════════════


class Meeting(Base):
    __tablename__ = "meetings"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    org_id = Column(
        Uuid(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    created_by = Column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    scheduled_at = Column(DateTime(timezone=True), nullable=False)
    duration_minutes = Column(Integer, nullable=False, default=60)
    platform = Column(Enum(MeetingPlatform), nullable=False, default=MeetingPlatform.OTHER)
    platform_meeting_id = Column(String, nullable=True)
    platform_join_url = Column(String, nullable=True)
    status = Column(Enum(MeetingStatus), nullable=False, default=MeetingStatus.DRAFT)

    # Calendar integration
    calendar_event_id = Column(String, nullable=True)
    calendar_provider = Column(String, nullable=True)

    # Agenda
    agenda_items = Column(JSON, nullable=False, default=list)

    # Survey phase
    survey_sent_at = Column(DateTime(timezone=True), nullable=True)
    survey_deadline = Column(DateTime(timezone=True), nullable=True)
    survey_participant_count = Column(Integer, nullable=False, default=0)
    survey_response_count = Column(Integer, nullable=False, default=0)
    generated_questions = Column(JSON, nullable=True)

    # Tension map
    tension_map = Column(JSON, nullable=True)
    tension_map_generated_at = Column(DateTime(timezone=True), nullable=True)
    facilitator_brief = Column(Text, nullable=True)

    # Live session
    live_session_started_at = Column(DateTime(timezone=True), nullable=True)
    live_session_ended_at = Column(DateTime(timezone=True), nullable=True)

    # Metadata
    tags = Column(JSON, default=list)
    domain = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    # Relationships
    organization = relationship("Organization", back_populates="meetings")
    participants = relationship(
        "MeetingParticipant", back_populates="meeting", cascade="all, delete-orphan"
    )
    survey_responses = relationship(
        "SurveyResponse", back_populates="meeting", cascade="all, delete-orphan"
    )
    live_session = relationship("LiveMeetingSession", back_populates="meeting", uselist=False)
    decisions = relationship("Decision", back_populates="meeting")


# ════════════════════════════════════════════════════════════════
# MEETING PARTICIPANTS
# ════════════════════════════════════════════════════════════════


class MeetingParticipant(Base):
    __tablename__ = "meeting_participants"
    __table_args__ = (UniqueConstraint("meeting_id", "user_id"),)

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    meeting_id = Column(
        Uuid(as_uuid=True), ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False
    )
    user_id = Column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    role = Column(Enum(ParticipantRole), nullable=False, default=ParticipantRole.PARTICIPANT)
    invited_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    survey_sent_at = Column(DateTime(timezone=True), nullable=True)
    survey_token = Column(String, unique=True, nullable=True)
    survey_completed_at = Column(DateTime(timezone=True), nullable=True)
    joined_live_at = Column(DateTime(timezone=True), nullable=True)
    left_live_at = Column(DateTime(timezone=True), nullable=True)

    meeting = relationship("Meeting", back_populates="participants")


# ════════════════════════════════════════════════════════════════
# SURVEY RESPONSES (anonymized at insert)
# ════════════════════════════════════════════════════════════════


class SurveyResponse(Base):
    __tablename__ = "survey_responses"
    __table_args__ = (UniqueConstraint("meeting_id", "respondent_hash"),)

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    meeting_id = Column(
        Uuid(as_uuid=True), ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False
    )
    respondent_hash = Column(String, nullable=False)
    submitted_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    responses = Column(JSON, nullable=False)

    meeting = relationship("Meeting", back_populates="survey_responses")


# ════════════════════════════════════════════════════════════════
# LIVE MEETING SESSIONS
# ════════════════════════════════════════════════════════════════


class LiveMeetingSession(Base):
    __tablename__ = "live_meeting_sessions"
    __table_args__ = (UniqueConstraint("meeting_id"),)

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    meeting_id = Column(
        Uuid(as_uuid=True), ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False
    )
    started_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    ended_at = Column(DateTime(timezone=True), nullable=True)
    total_seconds = Column(Integer, nullable=False, default=0)
    speaking_distribution = Column(JSON, nullable=False, default=dict)
    hippo_events = Column(JSON, nullable=False, default=list)
    groupthink_events = Column(JSON, nullable=False, default=list)
    missing_perspective_events = Column(JSON, nullable=False, default=list)
    total_alerts_delivered = Column(Integer, nullable=False, default=0)
    alerts_actioned = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    meeting = relationship("Meeting", back_populates="live_session")
    transcript_chunks = relationship(
        "LiveTranscriptChunk", back_populates="session", cascade="all, delete-orphan"
    )
    alerts = relationship(
        "IntelligenceAlert", back_populates="session", cascade="all, delete-orphan"
    )


# ════════════════════════════════════════════════════════════════
# LIVE TRANSCRIPT CHUNKS
# ════════════════════════════════════════════════════════════════


class LiveTranscriptChunk(Base):
    __tablename__ = "live_transcript_chunks"
    __table_args__ = (UniqueConstraint("session_id", "chunk_index"),)

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    session_id = Column(
        Uuid(as_uuid=True),
        ForeignKey("live_meeting_sessions.id", ondelete="CASCADE"),
        nullable=False,
    )
    chunk_index = Column(Integer, nullable=False)
    start_seconds = Column(Integer, nullable=False)
    end_seconds = Column(Integer, nullable=False)
    speaker_hash = Column(String, nullable=False)
    text = Column(Text, nullable=False)
    word_count = Column(Integer, nullable=True)
    embedding_id = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    session = relationship("LiveMeetingSession", back_populates="transcript_chunks")


# ════════════════════════════════════════════════════════════════
# INTELLIGENCE ALERTS
# ════════════════════════════════════════════════════════════════


class IntelligenceAlert(Base):
    __tablename__ = "intelligence_alerts"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    session_id = Column(
        Uuid(as_uuid=True),
        ForeignKey("live_meeting_sessions.id", ondelete="CASCADE"),
        nullable=False,
    )
    alert_type = Column(Enum(AlertType), nullable=False)
    urgency = Column(Enum(AlertUrgency), nullable=False, default=AlertUrgency.MEDIUM)
    triggered_at_seconds = Column(Integer, nullable=False)
    message = Column(Text, nullable=False)
    suggested_question = Column(Text, nullable=True)
    internal_reasoning = Column(Text, nullable=True)
    acknowledged_at = Column(DateTime(timezone=True), nullable=True)
    response = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    session = relationship("LiveMeetingSession", back_populates="alerts")


# ════════════════════════════════════════════════════════════════
# DECISIONS
# ════════════════════════════════════════════════════════════════


class Decision(Base):
    __tablename__ = "decisions"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    org_id = Column(
        Uuid(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    meeting_id = Column(
        Uuid(as_uuid=True), ForeignKey("meetings.id", ondelete="SET NULL"), nullable=True
    )
    created_by = Column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=False)
    domain = Column(String, nullable=False, default="other")
    decision_type = Column(Enum(DecisionType), nullable=False, default=DecisionType.OTHER)
    options_considered = Column(JSON, nullable=False, default=list)
    key_assumptions = Column(JSON, nullable=False, default=list)
    dissenting_views = Column(JSON, nullable=False, default=list)
    team_confidence = Column(Float, nullable=True)
    post_mortem_status = Column(
        Enum(PostMortemStatus), nullable=False, default=PostMortemStatus.PENDING
    )
    post_mortem_notes = Column(Text, nullable=True)
    post_mortem_completed_at = Column(DateTime(timezone=True), nullable=True)
    check_in_30d_at = Column(DateTime(timezone=True), nullable=True)
    check_in_90d_at = Column(DateTime(timezone=True), nullable=True)
    check_in_180d_at = Column(DateTime(timezone=True), nullable=True)
    check_in_30d_sent = Column(Boolean, nullable=False, default=False)
    check_in_90d_sent = Column(Boolean, nullable=False, default=False)
    check_in_180d_sent = Column(Boolean, nullable=False, default=False)
    embedding_id = Column(String, nullable=True)
    tags = Column(JSON, default=list)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    organization = relationship("Organization", back_populates="decisions")
    meeting = relationship("Meeting", back_populates="decisions")
    outcomes = relationship(
        "DecisionOutcome", back_populates="decision", cascade="all, delete-orphan"
    )


# ════════════════════════════════════════════════════════════════
# DECISION OUTCOMES
# ════════════════════════════════════════════════════════════════


class DecisionOutcome(Base):
    __tablename__ = "decision_outcomes"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    decision_id = Column(
        Uuid(as_uuid=True), ForeignKey("decisions.id", ondelete="CASCADE"), nullable=False
    )
    recorded_by = Column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False)
    check_in_period = Column(Enum(OutcomePeriod), nullable=False)
    recorded_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    outcome_verdict = Column(Enum(OutcomeVerdict), nullable=False)
    outcome_description = Column(Text, nullable=False)
    what_we_got_right = Column(Text, nullable=True)
    what_we_missed = Column(Text, nullable=True)
    key_assumptions_that_failed = Column(JSON, nullable=False, default=list)
    prediction_accuracy_score = Column(Float, nullable=True)
    lessons_learned = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    decision = relationship("Decision", back_populates="outcomes")


# ════════════════════════════════════════════════════════════════
# GROUP INTELLIGENCE PROFILE
# ════════════════════════════════════════════════════════════════


class GroupIntelligenceProfile(Base):
    __tablename__ = "group_intelligence_profiles"
    __table_args__ = (UniqueConstraint("org_id"),)

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    org_id = Column(
        Uuid(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    total_decisions_tracked = Column(Integer, nullable=False, default=0)
    decisions_with_outcomes = Column(Integer, nullable=False, default=0)
    overall_accuracy_score = Column(Float, nullable=True)
    confidence_calibration_score = Column(Float, nullable=True)
    identified_patterns = Column(JSON, nullable=False, default=list)
    domain_accuracy = Column(JSON, nullable=False, default=dict)
    avg_survey_response_rate = Column(Float, nullable=True)
    avg_speaking_time_gini = Column(Float, nullable=True)
    hippo_frequency_score = Column(Float, nullable=True)
    groupthink_frequency_score = Column(Float, nullable=True)
    recommended_practices = Column(JSON, nullable=False, default=list)
    last_pattern_run_at = Column(DateTime(timezone=True), nullable=True)
    last_updated = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    organization = relationship("Organization", back_populates="intelligence_profile")


# ════════════════════════════════════════════════════════════════
# AUDIT LOG (immutable, append-only)
# ════════════════════════════════════════════════════════════════


class AuditLog(Base):
    __tablename__ = "audit_log"

    id = Column(Integer, primary_key=True, autoincrement=True)
    org_id = Column(Uuid(as_uuid=True), nullable=False)
    user_id = Column(Uuid(as_uuid=True), nullable=True)
    action = Column(String, nullable=False)
    resource_type = Column(String, nullable=False)
    resource_id = Column(String, nullable=False)
    metadata_ = Column("metadata", JSON, nullable=False, default=dict)
    ip_address = Column(String, nullable=True)
    user_agent = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())


# ════════════════════════════════════════════════════════════════
# NOTIFICATIONS
# ════════════════════════════════════════════════════════════════


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    org_id = Column(
        Uuid(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    user_id = Column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title = Column(String, nullable=False)
    message = Column(Text, nullable=False)
    type = Column(String, nullable=False)  # "meeting_invite", "survey_ready", "pattern_detected"
    resource_id = Column(String, nullable=True)  # link to meeting_id, decision_id, etc.
    is_read = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    user = relationship("User")


# ════════════════════════════════════════════════════════════════
# PROMPT VERSIONING
# ════════════════════════════════════════════════════════════════


class PromptVersion(Base):
    __tablename__ = "prompt_versions"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    prompt_type = Column(String, nullable=False)
    version = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    is_active = Column(Boolean, nullable=False, default=False)
    experiment_traffic_pct = Column(Float, nullable=False, default=0.0)
    avg_quality_score = Column(Float, nullable=True)
    avg_latency_ms = Column(Integer, nullable=True)
    error_rate = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
