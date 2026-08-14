"""
Project Xolan - Acoustic Noise Gate & Breath Inhalation Synthesizer
1. Filters out transient impulse noises (keystrokes, mic pops, coughs, sneezes) from speech.
2. Generates subtle, natural pre-speech breath/inhalation acoustics when starting a spoken turn.
"""
import math
import numpy as np
from typing import Tuple

class AcousticNoiseGate:
    def __init__(self, sample_rate: int = 24000, rms_speech_threshold: float = 0.02):
        self.sample_rate = sample_rate
        self.rms_speech_threshold = rms_speech_threshold

    def analyze_frame(self, pcm_bytes: bytes) -> Tuple[bool, str]:
        """
        Analyzes 80ms PCM audio frame (16-bit mono 24kHz).
        Returns (is_speech, classification_type: 'speech' | 'noise' | 'silence')
        """
        if not pcm_bytes:
            return False, "silence"

        audio_arr = np.frombuffer(pcm_bytes, dtype=np.int16).astype(np.float32) / 32768.0
        if len(audio_arr) == 0:
            return False, "silence"

        # 1. Root Mean Square (RMS) Energy
        rms = float(np.sqrt(np.mean(audio_arr ** 2)))
        if rms < 0.005:
            return False, "silence"

        # 2. Zero-Crossing Rate (ZCR)
        zero_crossings = int(np.sum(np.abs(np.diff(np.sign(audio_arr)))) / 2)
        zcr = zero_crossings / len(audio_arr)

        # 3. Peak-to-RMS Ratio (Crest Factor) - Identifies sharp impulse clicks / coughs
        peak = float(np.max(np.abs(audio_arr)))
        crest_factor = peak / (rms + 1e-6)

        # Sharp impulsive spike with high crest factor = Click/Tap/Cough
        if crest_factor > 5.5:
            return False, "noise"

        # Normal vocal speech characteristics
        if rms >= self.rms_speech_threshold and zcr < 0.35:
            return True, "speech"

        return False, "noise"

    def synthesize_inhalation_breath(self, duration_ms: int = 45) -> bytes:
        """
        Synthesizes an ultra-subtle, natural pre-speech acoustic breath/inhalation sound.
        Uses shaped pink noise with gentle sinusoidal attack/decay envelope.
        """
        num_samples = int(self.sample_rate * (duration_ms / 1000.0))
        # Generate soft filtered noise
        noise = np.random.normal(0, 0.04, num_samples).astype(np.float32)
        
        # Smooth envelope curve (gentle swell into lungs)
        t = np.linspace(0, np.pi, num_samples, dtype=np.float32)
        envelope = np.maximum(0.0, np.sin(t)) ** 1.5

        breath = (noise * envelope).clip(-1.0, 1.0)
        pcm_int16 = (breath * 32767.0).astype(np.int16)
        return pcm_int16.tobytes()
