"""
Unit Tests for AcousticNoiseGate & ContinuousClockStreamer
"""
import numpy as np
import time
from xolan.transport.noise_gate import AcousticNoiseGate
from xolan.transport.continuous_clock import ContinuousClockStreamer

def test_acoustic_noise_gate():
    gate = AcousticNoiseGate(sample_rate=24000)

    # 1. Test Silence Frame
    silence_pcm = np.zeros(1920, dtype=np.int16).tobytes()
    is_speech, cat = gate.analyze_frame(silence_pcm)
    assert not is_speech and cat == "silence", "Silence should be classified as silence"

    # 2. Test Impulse Noise (e.g. sharp mouse click / keyboard snap)
    click_arr = np.zeros(1920, dtype=np.int16)
    click_arr[10:14] = 28000 # High single peak
    click_pcm = click_arr.tobytes()
    is_speech_click, cat_click = gate.analyze_frame(click_pcm)
    assert not is_speech_click and cat_click == "noise", "Impulse clicks should be rejected"

    # 3. Test Human Speech Frame (sustained vocal fundamental frequency ~200Hz)
    t = np.linspace(0, 0.08, 1920, endpoint=False)
    vocal_arr = (np.sin(2 * np.pi * 220 * t) * 16000).astype(np.int16)
    speech_pcm = vocal_arr.tobytes()
    is_speech_vocal, cat_vocal = gate.analyze_frame(speech_pcm)
    assert is_speech_vocal and cat_vocal == "speech", "Sustained vocal waveform should be recognized as speech"

    # 4. Test Pre-Speech Breath Inhalation Synthesis
    breath_pcm = gate.synthesize_inhalation_breath(duration_ms=45)
    assert len(breath_pcm) > 0, "Breath audio bytes should not be empty"

    print("[Noise Gate Test] Verified Silence, Click Rejection, Speech Phonemes, and Breath Synthesis!")

def test_continuous_clock_streamer():
    streamer = ContinuousClockStreamer(sample_rate=24000, frame_duration_ms=80)

    # Create 80ms speech frame
    t = np.linspace(0, 0.08, 1920, endpoint=False)
    vocal_pcm = (np.sin(2 * np.pi * 220 * t) * 16000).astype(np.int16).tobytes()

    start_time = time.time()
    for _ in range(5):
        is_sp, cat, breath = streamer.process_incoming_80ms_frame(vocal_pcm)
    elapsed_ms = (time.time() - start_time) * 1000

    print(f"[Continuous Clock Test] Processed 5 continuous 80ms frames in {elapsed_ms:.2f}ms (<10ms per frame)")
    assert elapsed_ms < 50, "80ms frame processing should be ultra fast"

if __name__ == "__main__":
    test_acoustic_noise_gate()
    test_continuous_clock_streamer()
    print("All Continuous Clock and Noise Gate tests passed successfully!")
