"""
Project Xolan - Dual-Track Stream Orchestrator
Simultaneously manages:
  1. Track 1: Real-Time Live Word Transcription & Subtitle Emission
  2. Track 2: Binary Neural Audio Chunk Playback
  3. Silent Background Task Execution & Generative UI Broadcast
"""
import base64
import asyncio
from typing import AsyncGenerator, Dict, Any, Optional, Callable
from xolan.transport.silent_plane import SilentControlPlaneParser
from xolan.transport.pipeline import SubSentenceTokenStreamer

class DualTrackStreamOrchestrator:
    def __init__(
        self,
        ui_broadcast_callback: Optional[Callable[[Dict[str, Any]], Any]] = None,
        tts_synthesizer: Optional[Callable[[str], Any]] = None
    ):
        self.silent_plane = SilentControlPlaneParser(ui_broadcast_callback=ui_broadcast_callback)
        self.tts_synthesizer = tts_synthesizer
        self.token_streamer = SubSentenceTokenStreamer(min_words=5)
        self.is_cancelled = False

    def cancel(self):
        """Cancels active stream generation on barge-in."""
        self.is_cancelled = True

    async def stream_dual_track_turn(
        self,
        token_iterator,
        send_json_callback: Callable[[Dict[str, Any]], Any]
    ):
        """
        Executes the dual-track streaming turn:
        - Sends live transcription events (Track 1)
        - Executes background tools silently (Silent Control Plane)
        - Synthesizes and sends audio chunks (Track 2)
        """
        self.is_cancelled = False

        for token in token_iterator:
            if self.is_cancelled:
                break

            # 1. Track 1: Emit Live Text Token for Subtitle Transcription
            await send_json_callback({
                "type": "transcript",
                "text": token
            })

            # 2. Silent Control Plane: Intercept tool call JSON silently
            speech_token, tool_event = self.silent_plane.process_token(token)

            # 3. Track 2: If speech token is clean, push to Audio Streamer
            if speech_token and not self.is_cancelled:
                clause = self.token_streamer.push_token(speech_token)
                if clause:
                    if self.is_cancelled:
                        break
                    if self.tts_synthesizer:
                        audio_bytes = await self.tts_synthesizer(clause)
                        if audio_bytes and not self.is_cancelled:
                            audio_b64 = base64.b64encode(audio_bytes).decode('utf-8')
                            await send_json_callback({
                                "type": "audio_chunk",
                                "audio": audio_b64,
                                "text": clause
                            })

        # 4. Flush remaining buffer at end of turn
        if not self.is_cancelled:
            rem_speech = self.silent_plane.flush()
            if rem_speech:
                self.token_streamer.push_token(rem_speech)

            final_clause = self.token_streamer.flush()
            if final_clause and not self.is_cancelled and self.tts_synthesizer:
                audio_bytes = await self.tts_synthesizer(final_clause)
                if audio_bytes and not self.is_cancelled:
                    audio_b64 = base64.b64encode(audio_bytes).decode('utf-8')
                    await send_json_callback({
                        "type": "audio_chunk",
                        "audio": audio_b64,
                        "text": final_clause
                    })

        if not self.is_cancelled:
            await send_json_callback({"type": "complete"})
