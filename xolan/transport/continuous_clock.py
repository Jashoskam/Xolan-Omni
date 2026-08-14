"""
Project Xolan - Continuous 80ms Fixed-Clock Audio Streaming Pipeline
Eliminates artificial turn-taking pauses by operating on continuous 80ms time slices.
Processes incoming 80ms frames, filters noise via AcousticNoiseGate, and emits immediate audio output.
"""
import time
import asyncio
from typing import Optional, Tuple, Callable, Dict, Any
from xolan.transport.noise_gate import AcousticNoiseGate
from xolan.transport.snac_codec import SNACAudioCodec

class ContinuousClockStreamer:
    def __init__(
        self,
        sample_rate: int = 24000,
        frame_duration_ms: int = 80,
        on_speech_start_callback: Optional[Callable[[], Any]] = None
    ):
        self.sample_rate = sample_rate
        self.frame_duration_ms = frame_duration_ms
        self.samples_per_frame = int(sample_rate * (frame_duration_ms / 1000.0))
        self.bytes_per_frame = self.samples_per_frame * 2 # 16-bit PCM

        self.noise_gate = AcousticNoiseGate(sample_rate=sample_rate)
        self.codec = SNACAudioCodec()
        self.on_speech_start = on_speech_start_callback

        self.consecutive_speech_frames = 0
        self.is_user_speaking = False

    def process_incoming_80ms_frame(self, pcm_frame: bytes) -> Tuple[bool, str, Optional[bytes]]:
        """
        Processes a single continuous 80ms PCM audio frame.
        Returns: (is_valid_speech, classification, optional_pre_speech_breath)
        """
        if len(pcm_frame) != self.bytes_per_frame:
            # Handle variable length buffers gracefully
            pass

        is_speech, category = self.noise_gate.analyze_frame(pcm_frame)

        breath_audio = None
        if is_speech:
            self.consecutive_speech_frames += 1
            if self.consecutive_speech_frames == 2:
                # Confirmed speech onset -> Trigger pre-speech inhalation
                self.is_user_speaking = True
                breath_audio = self.noise_gate.synthesize_inhalation_breath(duration_ms=45)
                if self.on_speech_start:
                    self.on_speech_start()
        else:
            if category == "silence":
                self.consecutive_speech_frames = max(0, self.consecutive_speech_frames - 1)
                if self.consecutive_speech_frames == 0:
                    self.is_user_speaking = False

        return is_speech, category, breath_audio
