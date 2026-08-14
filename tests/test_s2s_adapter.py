"""
Unit Tests for S2SAudioProjector (Hidden States -> Multi-Scale SNAC Tokens -> 24kHz PCM Audio)
"""
import torch
import time
from xolan.transport.s2s_adapter import S2SAudioProjector

def test_s2s_audio_projector():
    # Hidden dimension for Qwen 1.5B is 1536
    projector = S2SAudioProjector(hidden_dim=1536)

    # Simulated batch of transformer hidden states [batch=1, seq_len=4, hidden_dim=1536]
    dummy_hidden = torch.randn(1, 4, 1536)

    # Warm-up pass
    projector.project_hidden_to_pcm(dummy_hidden)

    # Benchmarked projection
    start_time = time.time()
    pcm_bytes = projector.project_hidden_to_pcm(dummy_hidden)
    elapsed_ms = (time.time() - start_time) * 1000

    print(f"[S2S Adapter Test] Projected hidden states to {len(pcm_bytes)} PCM bytes in {elapsed_ms:.2f}ms on {projector.device}")

    # Assertions
    assert len(pcm_bytes) > 0, "Decoded PCM audio bytes should not be empty"
    assert elapsed_ms < 60, f"S2S projection should take <60ms on Apple Silicon MPS, took {elapsed_ms:.2f}ms"

if __name__ == "__main__":
    test_s2s_audio_projector()
    print("S2S Audio Projector Adapter test passed successfully!")
