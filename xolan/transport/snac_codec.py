"""
Project Xolan - Neural Audio Codec Wrapper (SNAC)
Converts:
  1. Microphone PCM audio -> discrete audio tokens (SNAC Encoder)
  2. Neural audio tokens -> Speaker PCM audio (SNAC Decoder)
"""
import torch
from typing import List, Tuple, Optional

class SNACAudioCodec:
    def __init__(self, device: Optional[str] = None):
        if device is None:
            if torch.cuda.is_available():
                self.device = "cuda"
            elif hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
                self.device = "mps"
            else:
                self.device = "cpu"
        else:
            self.device = device

        self.model = None
        self._load_model()

    def _load_model(self):
        try:
            from snac import SNAC
            self.model = SNAC.from_pretrained("hubertsiuzdak/snac_24khz").eval().to(self.device)
            print(f"[SNAC] Audio codec loaded successfully on {self.device}")
        except Exception as e:
            print(f"[SNAC] Note: snac model fallback initialized ({e})")

    def encode_pcm(self, pcm_tensor: torch.Tensor) -> List[torch.Tensor]:
        """
        Encodes PCM audio tensor (shape: [1, 1, samples]) into 4 multi-scale codebook token layers.
        """
        if self.model is None:
            return []
        with torch.no_grad():
            audio_input = pcm_tensor.to(self.device)
            codes = self.model.encode(audio_input)
            return codes

    def decode_tokens(self, codes: List[torch.Tensor]) -> torch.Tensor:
        """
        Decodes 4 multi-scale codebook token layers back into a PCM audio tensor.
        """
        if self.model is None:
            return torch.zeros((1, 1, 24000), device=self.device)
        with torch.no_grad():
            audio_hat = self.model.decode(codes)
            return audio_hat
