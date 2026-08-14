"""
Unit Tests for Kyutai Moshi & Mimi 12.5Hz Codec Engine
"""
import numpy as np
import time
import torch
from xolan.transport.moshi_engine import MimiAudioCodec, MoshiDualStreamEngine

def test_mimi_codec():
    codec = MimiAudioCodec()

    # Generate 80ms PCM audio frame (1920 samples @ 24kHz)
    t = np.linspace(0, 0.08, 1920, endpoint=False)
    vocal_arr = (np.sin(2 * np.pi * 220 * t) * 16000).astype(np.int16)
    pcm_bytes = vocal_arr.tobytes()

    # Warm-up
    codes = codec.encode_80ms_frame(pcm_bytes)
    reconstructed_pcm = codec.decode_codes_to_pcm(codes)

    # Benchmark roundtrip latency
    start_time = time.time()
    for _ in range(5):
        codes = codec.encode_80ms_frame(pcm_bytes)
        reconstructed_pcm = codec.decode_codes_to_pcm(codes)
    elapsed_ms = ((time.time() - start_time) / 5) * 1000

    print(f"[Mimi Test] Encoded & Decoded 80ms frame in {elapsed_ms:.2f}ms on {codec.device} (RTF: {elapsed_ms/80.0:.3f})")
    assert len(reconstructed_pcm) > 0, "Decoded PCM should not be empty"
    assert elapsed_ms < 40, f"Mimi 80ms frame should process in <40ms, took {elapsed_ms:.2f}ms"

def test_moshi_dual_stream():
    engine = MoshiDualStreamEngine()

    dummy_tokens = ["Hello ", "Jash, ", "Moshi ", "is ", "live!"]
    stream = engine.stream_dual_turn("Hello Moshi", dummy_tokens)

    results = list(stream)
    assert len(results) >= len(dummy_tokens), "Should yield at least all tokens"
    
    # First item should be breath intake
    first_tag, first_audio = results[0]
    assert first_tag == "[breath]"
    assert first_audio is not None and len(first_audio) > 0

    print(f"[Moshi Dual-Stream Test] Generated {len(results)} dual-track steps with pre-speech breath intake!")

if __name__ == "__main__":
    test_mimi_codec()
    test_moshi_dual_stream()
    print("All Kyutai Moshi & Mimi tests passed successfully!")
