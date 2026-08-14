"""
Unit Tests for Native S2S Audio Token Stream & SNAC Codec Gateway
"""
import time
import numpy as np
from xolan.transport.s2s_stream import S2SSessionManager

def test_s2s_audio_codec_roundtrip():
    manager = S2SSessionManager(sample_rate=24000)

    # Generate 1.0 second of 440Hz sine wave PCM audio (24,000 samples @ 16-bit PCM)
    sample_rate = 24000
    duration = 1.0
    t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)
    sine_wave = (0.5 * np.sin(2 * np.pi * 440 * t) * 32767).astype(np.int16)
    pcm_bytes = sine_wave.tobytes()

    # Warm up MPS
    for _ in range(3):
        manager.process_incoming_frame(pcm_bytes[:4800])

    # Benchmarked iteration
    start_time = time.time()
    reconstructed_bytes, stats = manager.process_incoming_frame(pcm_bytes[:4800])
    frame_elapsed_ms = (time.time() - start_time) * 1000

    print(f"[S2S Test] Processed 100ms streaming frame in {frame_elapsed_ms:.2f}ms on {stats['device']}")
    print(f"[S2S Test] SNAC Token Layer Count: {stats['tokens']}")

    assert len(reconstructed_bytes) > 0, "Reconstructed PCM bytes should not be empty"
    assert stats["tokens"] > 0, "Tokens should be extracted by SNAC encoder"

if __name__ == "__main__":
    test_s2s_audio_codec_roundtrip()
    print("Native S2S Token Streaming test passed successfully!")
