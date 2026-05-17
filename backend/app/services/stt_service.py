import asyncio
import collections
import logging

from app.core.config import get_settings
from app.core.security import anonymize_speaker, utc_now
from app.services.websocket_manager import ws_manager

logger = logging.getLogger(__name__)
settings = get_settings()


class MeetingStreamProcessor:
    def __init__(self, session_id: str, meeting_id: str, tension_map: dict | None = None):
        self.session_id = session_id
        self.meeting_id = meeting_id
        self.tension_map = tension_map or {}
        self.transcript_buffer: collections.deque = collections.deque(maxlen=200)
        self.speaking_seconds: dict[str, int] = {}
        self.total_seconds = 0
        self.session_active = False
        self.alerts_delivered: list[dict] = []
        self.hippo_alerts_count = 0
        self.groupthink_alerts_count = 0
        self.mp_alerts_count = 0
        self.chunk_index = 0
        self.scheduled_duration_seconds = 3600
        self._eval_task: asyncio.Task | None = None

    async def start(self):
        if self._eval_task and not self._eval_task.done():
            return
        self.session_active = True
        self._eval_task = asyncio.create_task(self._intelligence_evaluation_loop())

    async def process_transcript_chunk(
        self, speaker_hash: str, text: str, start_seconds: int, duration: int
    ):
        """Process a transcript chunk, persist it, and broadcast to clients."""
        if not text:
            return

        # Update metrics
        self.speaking_seconds[speaker_hash] = self.speaking_seconds.get(speaker_hash, 0) + duration
        self.total_seconds += duration

        chunk = {
            "speaker_hash": speaker_hash,
            "text": text,
            "start_seconds": start_seconds,
            "timestamp": utc_now().isoformat()
        }
        self.transcript_buffer.append(chunk)

        # Broadcast to facilitator
        await ws_manager.broadcast(self.session_id, {"type": "transcript_chunk", "data": chunk})

        # Update speaking distribution
        await ws_manager.broadcast(self.session_id, {
            "type": "speaking_update",
            "data": {
                "distribution": [
                    {
                        "hash": k, 
                        "seconds": v, 
                        "pct": round(v / max(self.total_seconds, 1), 2)
                    } for k, v in self.speaking_seconds.items()
                ]
            }
        })

        self.chunk_index += 1

    async def _intelligence_evaluation_loop(self):

        if self._eval_task is None:
            self._eval_task = asyncio.create_task(self._intelligence_evaluation_loop())

    async def _intelligence_evaluation_loop(self):
        while self.session_active:
            await asyncio.sleep(30)
            if self.total_seconds < 300:
                continue
            alert = await self._evaluate()
            if alert and alert.get("action") == "intervene":
                await self._deliver_alert(alert)

    async def _evaluate(self) -> dict | None:
        from app.intelligence.agents.live_agent import detect_hippo, groupthink_precheck

        hippo = detect_hippo(
            self.speaking_seconds, self.total_seconds, self.total_seconds, self.hippo_alerts_count
        )
        if hippo:
            self.hippo_alerts_count += 1
            return hippo.to_dict()
        tension_areas = self.tension_map.get("tension_areas", [])
        if groupthink_precheck(self.transcript_buffer, tension_areas, self.total_seconds):
            return await self._llm_evaluate()
        elapsed_pct = self.total_seconds / max(self.scheduled_duration_seconds, 1)
        from app.intelligence.agents.live_agent import detect_missing_perspective

        mp = await detect_missing_perspective(
            self.transcript_buffer, tension_areas, elapsed_pct, self.mp_alerts_count
        )
        if mp:
            self.mp_alerts_count += 1
            return mp.to_dict()
        return {"action": "monitor"}

    async def _llm_evaluate(self) -> dict:
        try:
            from anthropic import AsyncAnthropic

            from app.core.config import get_settings
            from app.intelligence.agents.live_agent import LiveIntelligenceAgent

            client = AsyncAnthropic(api_key=get_settings().ANTHROPIC_API_KEY)
            if not client:
                return {"action": "monitor"}
            agent = LiveIntelligenceAgent(client)
            return await agent._llm_evaluate(
                self.tension_map,
                self.transcript_buffer,
                self.speaking_seconds,
                self.total_seconds,
                self.total_seconds,
                self.scheduled_duration_seconds,
                self.alerts_delivered,
            )
        except Exception:
            return {"action": "monitor"}

    async def _deliver_alert(self, alert: dict):
        self.alerts_delivered.append(alert)
        await ws_manager.broadcast(self.session_id, {"type": "intelligence_alert", "data": alert})

    async def end(self):
        self.session_active = False
        if self._eval_task:
            self._eval_task.cancel()
            self._eval_task = None
