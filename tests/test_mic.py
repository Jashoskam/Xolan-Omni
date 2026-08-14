"""
Test Hands-Free CoreAudio Microphone Listener Initialization
"""
import unittest
from xolan.transport.mic_listener import HandsFreeMicListener

class TestMicListener(unittest.TestCase):
    def test_mic_init(self):
        listener = HandsFreeMicListener()
        self.assertTrue(listener.is_available())
        self.assertIsNotNone(listener.device_id)

if __name__ == "__main__":
    unittest.main()
