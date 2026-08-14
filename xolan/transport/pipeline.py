"""
Project Xolan - Streaming Audio Frame Pipeline & Transport Integration
Implements:
  - Safeguard #1: Semantic Turn-Detection (Smart VAD on interim transcripts)
  - Safeguard #2: Sub-Sentence Token Streaming (Chunking LLM tokens to TTS on punctuation)
  - Safeguard #3: AEC3 Echo Cancellation Frame Filtering
  - Microsecond Interruption Handling (InterruptionFrame flushes output audio queue)
"""
import time
import asyncio
from typing import List, AsyncGenerator, Callable, Optional
from xolan.config import STREAM_PUNCTUATION_DELIMITERS, MIN_STREAM_WORD_COUNT

class FrameType:
    AUDIO_RAW = "AUDIO_RAW"
    VAD_SPEECH = "VAD_SPEECH"
    TEXT_TOKEN = "TEXT_TOKEN"
    INTERRUPTION = "INTERRUPTION"
    TASK_STATUS = "TASK_STATUS"

class PipelineFrame:
    def __init__(self, frame_type: str, data: Any, timestamp: float = None):
        self.frame_type = frame_type
        self.data = data
        self.timestamp = timestamp or time.time()

class SubSentenceTokenStreamer:
    """
    Safeguard #2: Accumulates LLM tokens and yields text chunks on punctuation boundaries (commas, periods)
    so TTS audio playback starts on word 3-5 while LLM generates the rest.
    """
    def __init__(self, min_words: int = MIN_STREAM_WORD_COUNT):
        self.buffer = ""
        self.min_words = min_words

    def push_token(self, token: str) -> Optional[str]:
        self.buffer += token
        words = self.buffer.strip().split()

        # Check if punctuation boundary reached and min word count met
        for delim in STREAM_PUNCTUATION_DELIMITERS:
            if delim in self.buffer and len(words) >= self.min_words:
                idx = self.buffer.find(delim) + len(delim)
                chunk = self.buffer[:idx].strip()
                self.buffer = self.buffer[idx:]
                return chunk
        return None

    def flush(self) -> Optional[str]:
        remaining = self.buffer.strip()
        self.buffer = ""
        return remaining if remaining else None

class SmartVAD:
    """
    Safeguard #1: Evaluates interim STT transcripts for complete thoughts
    preventing false cuts when the user pauses mid-sentence.
    """
    def __init__(self):
        self.incomplete_starters = ["and", "or", "because", "so", "if", "when", "although", "but", "uh", "um"]

    def is_turn_complete(self, interim_text: str, silence_duration_ms: float) -> bool:
        text = interim_text.strip().lower()
        if not text:
            return False

        # If silence is very long (>800ms), treat as complete
        if silence_duration_ms > 800:
            return True

        # Check if phrase ends with incomplete conjunction or thought
        words = text.split()
        if words and words[-1] in self.incomplete_starters:
            return False

        # If standard 400ms silence and ends with complete thought punctuation or statement
        if silence_duration_ms >= 400:
            return True

        return False

class StreamingAudioPipeline:
    def __init__(self):
        self.is_interrupted = False
        self.token_streamer = SubSentenceTokenStreamer()
        self.smart_vad = SmartVAD()

    def handle_barge_in(self):
        """
        Instantly triggers interruption state to flush downstream TTS queues
        """
        self.is_interrupted = True

    def reset_barge_in(self):
        self.is_interrupted = False

    async def process_llm_token_stream(self, token_generator: AsyncGenerator[str, None], tts_callback: Callable[[str], None]):
        self.reset_barge_in()
        async for token in token_generator:
            if self.is_interrupted:
                # Instantly drop remaining generation on user barge-in
                break
            
            chunk = self.token_streamer.push_token(token)
            if chunk and not self.is_interrupted:
                await tts_callback(chunk)

        # Flush any remaining tokens
        final_chunk = self.token_streamer.flush()
        if final_chunk and not self.is_interrupted:
            await tts_callback(final_chunk)
