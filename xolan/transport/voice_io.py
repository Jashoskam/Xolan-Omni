"""
Project Xolan - Industrial Fast Neural Voice & Expressive Prosody Engine
Supports:
  - Fast snappy speaking rate (+20% rate for fluid conversational pace)
  - Expressive human prosody & interjection tags ([gasp], [laugh], [chuckle], [sigh], [excited])
  - Non-blocking async queue (LLM token streaming never stalls on punctuation)
  - Microsecond barge-in cancellation
"""
import os
import sys
import time
import asyncio
import threading
import queue
import tempfile
import subprocess
from typing import Optional
import edge_tts

DEFAULT_NEURAL_VOICE = "en-US-AvaNeural"
DEFAULT_SPEED_RATE = "+20%"

class StreamingNeuralVoiceEngine:
    def __init__(self, voice: str = DEFAULT_NEURAL_VOICE, rate: str = DEFAULT_SPEED_RATE):
        self.voice = voice
        self.rate = rate
        self.audio_queue = queue.Queue()
        self.text_queue = queue.Queue()
        self.is_playing = False
        self.current_playback_proc: Optional[subprocess.Popen] = None
        self.is_interrupted = False
        
        # Start background audio synthesis thread & playback worker thread
        self.synth_thread = threading.Thread(target=self._text_synth_loop, daemon=True)
        self.synth_thread.start()

        self.playback_thread = threading.Thread(target=self._audio_playback_worker, daemon=True)
        self.playback_thread.start()

    def is_active_speaking(self) -> bool:
        """
        Returns True if the engine is currently synthesizing or playing audio.
        """
        return self.is_playing or not self.text_queue.empty() or not self.audio_queue.empty()

    def wait_until_done(self, timeout: float = 15.0):
        """
        Waits until all enqueued text clauses are synthesized and played over the speaker.
        """
        start_t = time.time()
        while self.is_active_speaking() and not self.is_interrupted:
            time.sleep(0.05)
            if time.time() - start_t > timeout:
                break

    def stop_speaking(self):
        """
        Microsecond Barge-In: Flushes text & audio queues, terminates active playback process
        """
        self.is_interrupted = True
        with self.text_queue.mutex:
            self.text_queue.queue.clear()
        with self.audio_queue.mutex:
            self.audio_queue.queue.clear()

        if self.current_playback_proc and self.current_playback_proc.poll() is None:
            try:
                self.current_playback_proc.terminate()
                self.current_playback_proc.wait(timeout=0.05)
            except Exception:
                pass
            self.current_playback_proc = None
        self.is_playing = False

    def reset_interruption(self):
        self.is_interrupted = False

    def enqueue_clause(self, clause_text: str):
        """
        Non-blocking enqueue: Pushes clause text into background synthesis queue immediately.
        Tokens never stall!
        """
        if not self.is_interrupted and clause_text.strip():
            self.text_queue.put(clause_text)

    def _text_synth_loop(self):
        """
        Background synthesis loop running async Edge-TTS requests continuously
        """
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        while True:
            try:
                text_chunk = self.text_queue.get()
                if text_chunk is None:
                    break
                if not self.is_interrupted:
                    loop.run_until_complete(self._synthesize_text_chunk(text_chunk))
                self.text_queue.task_done()
            except Exception:
                pass

    async def _synthesize_text_chunk(self, clause_text: str):
        if self.is_interrupted or not clause_text.strip():
            return

        clean_text = clause_text
        custom_rate = self.rate
        custom_pitch = "+0Hz"

        # Expressive Prosody & Interjection Handlers
        if "[gasp]" in clean_text or "*gasp*" in clean_text:
            clean_text = clean_text.replace("[gasp]", "... Ah! ").replace("*gasp*", "... Ah! ")
            custom_pitch = "+6Hz"
            custom_rate = "+25%"

        if "[laugh]" in clean_text or "[chuckle]" in clean_text or "haha" in clean_text.lower():
            clean_text = clean_text.replace("[laugh]", " haha, ").replace("[chuckle]", " hehe, ")
            custom_pitch = "+8Hz"
            custom_rate = "+24%"

        if "[sigh]" in clean_text or "*sigh*" in clean_text:
            clean_text = clean_text.replace("[sigh]", "... phew, ").replace("*sigh*", "... phew, ")
            custom_pitch = "-4Hz"
            custom_rate = "+10%"

        if "[excited]" in clean_text:
            clean_text = clean_text.replace("[excited]", "")
            custom_pitch = "+7Hz"
            custom_rate = "+26%"

        for tag in ["[thoughtful]", "[warm]", "[empathetic]", "[attentive]", "[curious]"]:
            clean_text = clean_text.replace(tag, "")

        clean_text = clean_text.strip()
        if not clean_text:
            return

        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp_file:
                tmp_path = tmp_file.name

            communicate = edge_tts.Communicate(clean_text, self.voice, rate=custom_rate, pitch=custom_pitch)
            await communicate.save(tmp_path)

            if not self.is_interrupted:
                self.audio_queue.put(tmp_path)
        except Exception:
            if sys.platform == "darwin" and not self.is_interrupted:
                cmd = ["say", "-v", "Samantha", "-r", "210", clean_text]
                try:
                    p = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    p.wait()
                except Exception:
                    pass

    def speak_text(self, text: str, block: bool = True):
        self.enqueue_clause(text)

    def _audio_playback_worker(self):
        while True:
            try:
                audio_file = self.audio_queue.get()
                if audio_file is None:
                    break

                if self.is_interrupted:
                    if os.path.exists(audio_file):
                        os.remove(audio_file)
                    self.audio_queue.task_done()
                    continue

                self.is_playing = True
                if sys.platform == "darwin":
                    cmd = ["afplay", audio_file]
                else:
                    cmd = ["ffplay", "-nodisp", "-autoexit", audio_file]

                try:
                    self.current_playback_proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    self.current_playback_proc.wait()
                except Exception:
                    pass
                finally:
                    self.current_playback_proc = None
                    self.is_playing = False
                    if os.path.exists(audio_file):
                        try:
                            os.remove(audio_file)
                        except Exception:
                            pass
                    self.audio_queue.task_done()
            except Exception:
                pass

NativeAudioEngine = StreamingNeuralVoiceEngine
