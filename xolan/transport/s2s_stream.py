"""
Project Xolan - Native Speech-to-Speech (S2S) Audio Token Streaming Gateway
Manages real-time full-duplex binary PCM audio streams over /ws/s2s.
Encodes 16kHz/24kHz PCM frames to SNAC multi-scale discrete audio tokens and decodes back to PCM on Apple Silicon MPS GPU!
"""
import torch
import numpy as np
import io
import asyncio
from typing import AsyncGenerator, Optional, Tuple
from xolan.transport.snac_codec import SNACAudioCodec

class S2SSessionManager:
    def __init__(self, sample_rate: int = 24000):
        self.sample_rate = sample_rate
        self.codec = SNACAudioCodec()
        self.frame_size = int(self.sample_rate * 0.02)  # 20ms frame = 480 samples at 24kHz

    def pcm_bytes_to_tensor(self, pcm_bytes: bytes) -> torch.Tensor:
        """
        Converts raw 16-bit signed PCM audio bytes into a normalized float32 PyTorch tensor [1, 1, samples].
        """
        # Convert int16 bytes to numpy array
        int16_arr = np.frombuffer(pcm_bytes, dtype=np.int16)
        float32_arr = int16_arr.astype(np.float32) / 32768.0
        tensor = torch.from_numpy(float32_arr).unsqueeze(0).unsqueeze(0)
        return tensor

    def tensor_to_pcm_bytes(self, audio_tensor: torch.Tensor) -> bytes:
        """
        Converts float32 PyTorch audio tensor [1, 1, samples] back into raw 16-bit PCM bytes.
        """
        float_arr = audio_tensor.squeeze().cpu().numpy()
        clamped = np.clip(float_arr, -1.0, 1.0)
        int16_arr = (clamped * 32767.0).astype(np.int16)
        return int16_arr.tobytes()

    def process_incoming_frame(self, pcm_bytes: bytes) -> Tuple[bytes, dict]:
        """
        End-to-End Neural Audio Tokenizer Cycle:
        1. Encodes raw PCM -> Discrete SNAC audio codebooks on Apple Silicon MPS GPU
        2. Decodes tokens -> Reconstructed 24kHz PCM output
        Returns:
          - (output_pcm_bytes, token_stats)
        """
        if len(pcm_bytes) == 0:
            return b"", {"tokens": 0}

        input_tensor = self.pcm_bytes_to_tensor(pcm_bytes)
        
        # SNAC Multi-Scale Neural Tokenization
        codes = self.codec.encode_pcm(input_tensor)
        token_count = sum([c.numel() for c in codes]) if codes else 0

        # Decode tokens back into raw PCM audio stream
        output_tensor = self.codec.decode_tokens(codes)
        output_pcm_bytes = self.tensor_to_pcm_bytes(output_tensor)

        stats = {
            "tokens": token_count,
            "device": self.codec.device,
            "samples": input_tensor.shape[-1]
        }
        return output_pcm_bytes, stats
