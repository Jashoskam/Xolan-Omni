"""
Test StreamingNeuralVoiceEngine wait_until_done and speaking status
"""
import unittest
from xolan.transport.voice_io import StreamingNeuralVoiceEngine

class TestVoiceEngine(unittest.TestCase):
    def test_voice_wait_until_done(self):
        engine = StreamingNeuralVoiceEngine()
        self.assertFalse(engine.is_active_speaking())
        engine.wait_until_done(timeout=0.5)
        engine.stop_speaking()

if __name__ == "__main__":
    unittest.main()
