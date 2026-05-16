import logging
import json
import asyncio
from typing import Callable, Any
from app.core.config import get_settings
from app.core.security import anonymize_speaker

logger = logging.getLogger(__name__)
settings = get_settings()

class DeepgramSTTService:
    """Service to handle real-time Speech-to-Text via Deepgram."""

    def __init__(self, meeting_id: str, on_transcript: Callable):
        self.meeting_id = meeting_id
        self.on_transcript = on_transcript
        self.api_key = settings.DEEPGRAM_API_KEY
        self.dg_client = None
        self._connection = None

    async def start(self):
        """Start the Deepgram WebSocket connection."""
        if not self.api_key:
            logger.warning("No DEEPGRAM_API_KEY found. STT will be disabled.")
            return

        try:
            from deepgram import DeepgramClient, LiveOptions, LiveTranscriptionEvents
            
            client = DeepgramClient(self.api_key)
            
            options = LiveOptions(
                model="nova-2",
                punctuate=True,
                language="en-US",
                encoding="linear16",
                channels=1,
                sample_rate=16000,
                diarize=True,
                interim_results=False,
            )

            self._connection = client.listen.live.v("1")

            def on_message(self, result, **kwargs):
                sentence = result.channel.alternatives[0].transcript
                if len(sentence) == 0:
                    return
                
                # Diarization: get speaker
                speaker = result.channel.alternatives[0].words[0].speaker if result.channel.alternatives[0].words else 0
                speaker_id = f"speaker_{speaker}"
                
                # Anonymize
                speaker_hash = anonymize_speaker(speaker_id, self.meeting_id)
                
                asyncio.run_coroutine_threadsafe(
                    self.on_transcript(
                        speaker_hash=speaker_hash,
                        text=sentence,
                        start_seconds=int(result.start),
                        duration=int(result.duration)
                    ),
                    asyncio.get_event_loop()
                )

            self._connection.on(LiveTranscriptionEvents.Transcript, on_message)
            
            await self._connection.start(options)
            logger.info(f"Deepgram STT started for meeting {self.meeting_id}")

        except Exception as e:
            logger.error(f"Failed to start Deepgram STT: {e}")

    async def send_audio(self, audio_data: bytes):
        """Send audio data to Deepgram."""
        if self._connection:
            await self._connection.send(audio_data)

    async def stop(self):
        """Stop the Deepgram connection."""
        if self._connection:
            await self._connection.finish()
            logger.info(f"Deepgram STT stopped for meeting {self.meeting_id}")
