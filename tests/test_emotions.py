"""
Unit Tests for Emotional Vocal Prosody & Human Laughter Reactions
"""
from xolan.transport.attentive_listener import format_human_prosody

def test_emotional_prosody_rendering():
    # 1. Test Laughter
    text_laugh = "[laugh] That was so funny!"
    clean, pitch, rate, vol = format_human_prosody(text_laugh)
    assert "haha" in clean, "Should translate [laugh] to natural vocal laughter"
    assert pitch == "+10Hz", "Pitch should be elevated for humor"
    print(f"[Emotion Test] Laughter: '{clean}' (pitch={pitch}, rate={rate})")

    # 2. Test Playful Whine
    text_whine = "[whine] Don't tease me like that!"
    clean, pitch, rate, vol = format_human_prosody(text_whine)
    assert "oh come on" in clean, "Should translate [whine] to playful complaining"
    assert pitch == "+12Hz", "Pitch should be expressive for whining"
    print(f"[Emotion Test] Whine: '{clean}' (pitch={pitch}, rate={rate})")

    # 3. Test Surprise / Gasp
    text_gasp = "[gasp] That is crazy!"
    clean, pitch, rate, vol = format_human_prosody(text_gasp)
    assert "oh!" in clean, "Should translate [gasp] to natural intake"
    assert pitch == "+14Hz", "Pitch should be elevated for surprise"
    print(f"[Emotion Test] Gasp: '{clean}' (pitch={pitch}, rate={rate})")

if __name__ == "__main__":
    test_emotional_prosody_rendering()
    print("All Emotional Vocal Expression tests passed successfully!")
