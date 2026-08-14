"""
Project Xolan - Dual-Track Speech-to-Speech (S2S) Audio Projector Adapter
Neural projection module mapping transformer hidden representations directly into
4-layer multi-scale SNAC discrete audio codebook tokens on Apple Silicon MPS GPU!
"""
import torch
import torch.nn as nn
from typing import List, Tuple, Optional
from xolan.transport.snac_codec import SNACAudioCodec

class S2SAudioProjector(nn.Module):
    """
    Lightweight residual projection head mapping LLM hidden state vectors [batch, seq_len, hidden_dim]
    into 3 multi-scale SNAC discrete audio codebook token layers (1x, 2x, 4x temporal rates).
    """
    def __init__(self, hidden_dim: int = 1536, codebook_size: int = 4096, device: Optional[str] = None):
        super().__init__()
        if device is None:
            if torch.cuda.is_available():
                self.device = "cuda"
            elif hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
                self.device = "mps"
            else:
                self.device = "cpu"
        else:
            self.device = device

        self.hidden_dim = hidden_dim
        self.codebook_size = codebook_size

        # 2-Layer Residual MLP Projector
        self.mlp = nn.Sequential(
            nn.LayerNorm(hidden_dim),
            nn.Linear(hidden_dim, hidden_dim),
            nn.GELU(),
            nn.Linear(hidden_dim, hidden_dim)
        )

        # 3 Hierarchical Multi-Scale SNAC Codebook Output Heads
        # Layer 0 (1x rate: [B, T])
        self.head_layer0 = nn.Linear(hidden_dim, codebook_size)
        # Layer 1 (2x rate: [B, 2T])
        self.head_layer1 = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim * 2),
            nn.GELU()
        )
        self.out_layer1 = nn.Linear(hidden_dim, codebook_size)
        # Layer 2 (4x rate: [B, 4T])
        self.head_layer2 = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim * 4),
            nn.GELU()
        )
        self.out_layer2 = nn.Linear(hidden_dim, codebook_size)

        self.to(self.device)
        self.eval()

        # Neural Audio Codec (SNAC 24kHz)
        self.codec = SNACAudioCodec(device=self.device)

    def forward(self, hidden_states: torch.Tensor) -> List[torch.Tensor]:
        """
        Projects hidden state tensor [batch, seq_len, hidden_dim] into 3 multi-scale codebook token layers.
        """
        h = hidden_states.to(self.device)
        B, T, D = h.shape
        proj = h + self.mlp(h)

        # Layer 0: [B, T]
        l0 = self.head_layer0(proj)
        codes_l0 = torch.argmax(l0, dim=-1)

        # Layer 1: [B, 2T]
        h1 = self.head_layer1(proj).view(B, T * 2, D)
        l1 = self.out_layer1(h1)
        codes_l1 = torch.argmax(l1, dim=-1)

        # Layer 2: [B, 4T]
        h2 = self.head_layer2(proj).view(B, T * 4, D)
        l2 = self.out_layer2(h2)
        codes_l2 = torch.argmax(l2, dim=-1)

        return [codes_l0, codes_l1, codes_l2]

    def project_hidden_to_pcm(self, hidden_states: torch.Tensor) -> bytes:
        """
        End-to-end forward pass:
        LLM Hidden States -> Multi-scale SNAC discrete tokens -> 24kHz PCM audio bytes
        """
        with torch.no_grad():
            codes = self.forward(hidden_states)
            audio_tensor = self.codec.decode_tokens(codes)

            # Convert float32 tensor [1, 1, samples] to 16-bit PCM bytes
            float_arr = audio_tensor.squeeze().cpu().numpy()
            int16_arr = (float_arr.clip(-1.0, 1.0) * 32767.0).astype("int16")
            return int16_arr.tobytes()
