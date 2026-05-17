"""Quorum Live Session Router — real-time intelligence, transcript streaming, and alerts."""

import asyncio
import json
import logging
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Request, WebSocket, WebSocketDisconnect
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import CurrentUser, get_current_user, get_current_user_from_token, get_db_with_rls
from app.core.database import async_session_factory
from app.core.exceptions import NotFoundError, ValidationError
from app.core.security import utc_now
from app.models.models import (
    LiveMeetingSession,
    Meeting,
    MeetingStatus,
)
from app.schemas.schemas import SessionStartResponse, SessionSummaryResponse

logger = logging.getLogger("quorum.sessions")
router = APIRouter(prefix="/meetings/{meeting_id}/session", tags=["live-session"])


# In-memory session manager for WebSocket connections
class ConnectionManager:
    def __init__(self):
        self.active_connections: dict[str, list[WebSocket]] = {}

    async def connect(self, meeting_id: str, websocket: WebSocket):
        await websocket.accept()
        if meeting_id not in self.active_connections:
            self.active_connections[meeting_id] = []
        self.active_connections[meeting_id].append(websocket)

    def disconnect(self, meeting_id: str, websocket: WebSocket):
        if meeting_id in self.active_connections:
            if websocket in self.active_connections[meeting_id]:
                self.active_connections[meeting_id].remove(websocket)
            if not self.active_connections[meeting_id]:
                del self.active_connections[meeting_id]

    async def send_personal_message(self, message: dict, websocket: WebSocket):
        await websocket.send_json(message)

    async def broadcast(self, meeting_id: str, message: dict):
        if meeting_id in self.active_connections:
            for connection in self.active_connections[meeting_id]:
                await connection.send_json(message)


manager = ConnectionManager()


@router.post("/start", response_model=SessionStartResponse, status_code=201)
async def start_session(
    meeting_id: UUID,
    request: Request,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_with_rls),
):
    """Start a live meeting session."""
    result = await db.execute(
        select(Meeting).where(Meeting.id == meeting_id, Meeting.org_id == current_user.org_id)
    )
    meeting = result.scalar_one_or_none()
    if not meeting:
        raise NotFoundError("meeting", str(meeting_id))

    if meeting.status not in (
        MeetingStatus.DRAFT,
        MeetingStatus.SURVEY_CLOSED,
        MeetingStatus.SURVEY_OPEN,
    ):
        raise ValidationError(f"Cannot start session for meeting in {meeting.status} state")

    meeting.status = MeetingStatus.LIVE
    meeting.live_session_started_at = utc_now()

    # Create or update live session record
    session_q = await db.execute(
        select(LiveMeetingSession).where(LiveMeetingSession.meeting_id == meeting_id)
    )
    session = session_q.scalar_one_or_none()
    if session:
        # Debugging: check total_seconds
        logger.info(f"Session end summary: total_seconds={session.total_seconds}")
    if not session:
        session = LiveMeetingSession(meeting_id=meeting_id)
        db.add(session)
    else:
        session.started_at = utc_now()
        session.ended_at = None

    await db.commit()
    await db.refresh(session)

    ws_scheme = "wss" if request.url.scheme == "https" else "ws"
    ws_url = f"{ws_scheme}://{request.url.netloc}/api/v1/meetings/{meeting_id}/session/stream"

    return SessionStartResponse(
        session_id=session.id, started_at=session.started_at, websocket_url=ws_url
    )


@router.post("/end", response_model=SessionSummaryResponse)
async def end_session(
    meeting_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_with_rls),
):
    """End a live meeting session manually."""
    from app.api.routers.meetings import end_meeting

    # Reuse the end_meeting logic but return the summary schema
    meeting_response = await end_meeting(meeting_id, current_user, db)

    # Re-fetch session after end_meeting might have updated total_seconds
    session_q = await db.execute(
        select(LiveMeetingSession).where(LiveMeetingSession.meeting_id == meeting_id)
    )
    session = session_q.scalar_one_or_none()

    # Broadcast session ended to WebSocket with accumulated stats
    await manager.broadcast(
        str(meeting_id),
        {
            "type": "session_ended",
            "data": {
                "total_seconds": session.total_seconds if session else 0,
                "duration_minutes": (session.total_seconds // 60) if session else 0,
                "speaking_distribution": (
                    [{"speaker": k, "pct": v} for k, v in (session.speaking_distribution or {}).items()]
                    if session else []
                ),
                "alerts_delivered": session.hippo_events if session else [],
                "alerts_count": len(session.hippo_events) if session and session.hippo_events else 0,
                "decisions_marked": 0,
            },
        },
    )

    if session:
        await db.refresh(session)

    return SessionSummaryResponse(
        session_id=session.id if session else uuid4(),
        duration_minutes=(session.total_seconds // 60) if session else 0,
        speaking_distribution=(
            [{"speaker": k, "pct": v} for k, v in (session.speaking_distribution or {}).items()]
            if session
            else []
        ),
        alerts_delivered=session.hippo_events if session else [],
        decisions_marked=0,
    )


@router.websocket("/stream")
async def websocket_stream(
    websocket: WebSocket,
    meeting_id: str,
):
    """WebSocket for real-time meeting intelligence."""
    token = websocket.query_params.get("token")
    if not token:
        await websocket.close(code=4401, reason="Missing authentication token")
        return

    try:
        meeting_uuid = UUID(meeting_id)
    except ValueError:
        await websocket.close(code=4400, reason="Invalid meeting id")
        return

    async with async_session_factory() as auth_db:
        current_user: CurrentUser
        try:
            current_user = await get_current_user_from_token(token, auth_db)
        except Exception:
            await websocket.close(code=4401, reason="Invalid authentication token")
            return

        meeting_q = await auth_db.execute(
            select(Meeting).where(
                Meeting.id == meeting_uuid,
                Meeting.org_id == current_user.org_id,
            )
        )
        meeting = meeting_q.scalar_one_or_none()
        if not meeting:
            await websocket.close(code=4403, reason="Meeting access forbidden")
            return

    await manager.connect(meeting_id, websocket)
    logger.info(f"WebSocket connected for meeting {meeting_id}")

    sim_task: asyncio.Task | None = None
    live_eval_task: asyncio.Task | None = None
    try:
        sim_task = asyncio.create_task(simulate_meeting_intelligence(meeting_id))
        live_eval_task = asyncio.create_task(run_live_intelligence(meeting_id))

        while True:
            data = await websocket.receive_text()
            message = json.loads(data)

            if message.get("type") == "ping":
                await manager.send_personal_message(
                    {"type": "pong", "timestamp": int(utc_now().timestamp())}, websocket
                )

            elif message.get("type") == "acknowledge_alert":
                alert_id = message.get("alert_id")
                response = message.get("response")
                logger.info(f"Alert {alert_id} acknowledged: {response}")
                # Update DB in real app

            elif message.get("type") == "mark_decision":
                logger.info(f"Decision marked: {message.get('title')}")
                # Trigger decision creation in real app

    except WebSocketDisconnect:
        manager.disconnect(meeting_id, websocket)
        logger.info(f"WebSocket disconnected for meeting {meeting_id}")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        manager.disconnect(meeting_id, websocket)
    finally:
        if sim_task:
            sim_task.cancel()
        if live_eval_task:
            live_eval_task.cancel()


async def run_live_intelligence(meeting_id: str):
    """Runs the LiveIntelligenceAgent evaluation loop during an active meeting."""
    import os
    from collections import deque

    from app.core.config import get_settings
    from app.intelligence.agents.factory import AgentFactory
    from app.services.websocket_manager import ws_manager

    try:
        agent = AgentFactory.get_live_intelligence()
        speaking_seconds: dict[str, int] = {}
        total_seconds = 0
        transcript_buffer: deque = deque(maxlen=200)
        alerts_delivered: list[dict] = []
        hippo_count = 0
        mp_count = 0
        tension_map = {}
        scheduled_duration = 3600
        eval_cycles = 0

        while True:
            await asyncio.sleep(30)
            eval_cycles += 1
            elapsed_seconds = eval_cycles * 30
            total_seconds = max(total_seconds, elapsed_seconds)

            if total_seconds < 300:
                continue

            result = await agent.evaluate(
                speaking_seconds=speaking_seconds,
                total_seconds=total_seconds,
                elapsed_seconds=elapsed_seconds,
                transcript_buffer=transcript_buffer,
                tension_map=tension_map,
                alerts_delivered=alerts_delivered,
                hippo_alerts_count=hippo_count,
                mp_alerts_count=mp_count,
                scheduled_duration=scheduled_duration,
            )

            if result.get("action") == "intervene":
                alert_type = result.get("type", "alert")
                if alert_type == "hippo":
                    hippo_count += 1
                elif alert_type == "missing_perspective":
                    mp_count += 1
                alerts_delivered.append(result)

                await manager.broadcast(
                    meeting_id,
                    {
                        "type": "intelligence_alert",
                        "data": {
                            "alert_id": str(uuid4()),
                            "type": alert_type,
                            "urgency": result.get("urgency", "medium"),
                            "message": result.get("message", ""),
                            "suggested_question": result.get("suggested_question", ""),
                            "timestamp_seconds": total_seconds,
                        },
                    },
                )

            await manager.broadcast(
                meeting_id,
                {
                    "type": "speaking_update",
                    "data": {
                        "distribution": [
                            {"hash": k, "seconds": v, "pct": round(v / max(total_seconds, 1), 2)}
                            for k, v in speaking_seconds.items()
                        ]
                    },
                },
            )
    except asyncio.CancelledError:
        logger.info(f"Live intelligence loop cancelled for meeting {meeting_id}")
    except Exception as e:
        logger.error(f"Live intelligence loop error: {e}")


async def simulate_meeting_intelligence(meeting_id: str):
    """Simulates incoming transcript and intelligence alerts for demo purposes."""
    import random

    await asyncio.sleep(2)

    speakers = [
        {"hash": "alex_hash", "label": "Alex J."},
        {"hash": "sarah_hash", "label": "Sarah C."},
        {"hash": "michael_hash", "label": "Michael P."},
        {"hash": "jen_hash", "label": "Jennifer W."},
    ]

    speaking_seconds = {s["hash"]: random.randint(100, 300) for s in speakers}

    # ── Simulation Loop (Run for ~2 mins or until session ends) ──
    for i in range(20):
        # 1. Update Speaking Distribution
        speaker = random.choice(speakers)
        speaking_seconds[speaker["hash"]] += random.randint(5, 15)

        total_seconds = sum(speaking_seconds.values())
        distribution = [
            {
                "hash": s["hash"],
                "label": s["label"],
                "seconds": speaking_seconds[s["hash"]],
                "pct": round(speaking_seconds[s["hash"]] / total_seconds, 2),
            }
            for s in speakers
        ]

        await manager.broadcast(
            meeting_id, {"type": "speaking_update", "data": {"distribution": distribution}}
        )

        # 2. Randomly send an alert
        if i == 5:
            await manager.broadcast(
                meeting_id,
                {
                    "type": "intelligence_alert",
                    "data": {
                        "alert_id": str(uuid4()),
                        "type": "hippo",
                        "urgency": "medium",
                        "message": f"{distribution[0]['label']} is dominating the conversation ({int(distribution[0]['pct'] * 100)}%).",
                        "suggested_question": f"{distribution[1]['label']}, what's your take on this?",
                        "timestamp_seconds": total_seconds,
                    },
                },
            )
        elif i == 12:
            await manager.broadcast(
                meeting_id,
                {
                    "type": "intelligence_alert",
                    "data": {
                        "alert_id": str(uuid4()),
                        "type": "groupthink",
                        "urgency": "high",
                        "message": "High agreement detected. Surface tension by asking about the 'pre-mortem' risks.",
                        "suggested_question": "If this project failed in 6 months, why would that have happened?",
                        "timestamp_seconds": total_seconds,
                    },
                },
            )

        # 3. Send transcript chunk
        await manager.broadcast(
            meeting_id,
            {
                "type": "transcript_chunk",
                "data": {
                    "speaker_hash": speaker["hash"],
                    "speaker_label": speaker["label"],
                    "text": random.choice(
                        [
                            "We need to prioritize the security audit first.",
                            "The timeline seems aggressive, but doable with the right resources.",
                            "I'm worried about the integration with our legacy ERP.",
                            "What if we delayed the mobile launch by two weeks?",
                            "The consensus seems to be that we should proceed.",
                        ]
                    ),
                    "start_seconds": total_seconds,
                },
            },
        )

        await asyncio.sleep(random.randint(4, 7))
