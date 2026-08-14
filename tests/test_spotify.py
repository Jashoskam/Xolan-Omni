"""
Unit Tests for Spotify Engine, Mood DJ & Silent Control Plane Interception
"""
from xolan.tools.spotify_tool import spotify_engine
from xolan.transport.silent_plane import SilentControlPlaneParser

def test_spotify_engine():
    # 1. Test Now Playing Inspection
    now_playing = spotify_engine.get_now_playing()
    assert "title" in now_playing, "Now playing should have track title"
    assert "artist" in now_playing, "Now playing should have artist"
    assert now_playing.get("type") == "spotify_widget"
    print(f"[Spotify Test] Now Playing: {now_playing.get('title')} by {now_playing.get('artist')}")

    # 2. Test Autonomous Mood DJ (Drop the Beat)
    dj_track = spotify_engine.curate_mood_dj("drop the beat")
    assert "title" in dj_track, "DJ track should have title"
    assert "uri" in dj_track, "DJ track should have Spotify URI"
    print(f"[Spotify Test] Autonomous DJ (Beat Drop): {dj_track.get('title')} ({dj_track.get('vibe')})")

    # 3. Test Autonomous Mood DJ (Chill Focus)
    chill_track = spotify_engine.curate_mood_dj("chill lofi music for focus")
    assert "title" in chill_track, "Chill track should have title"
    print(f"[Spotify Test] Autonomous DJ (Chill Focus): {chill_track.get('title')} ({chill_track.get('vibe')})")

def test_silent_plane_spotify_interception():
    emitted_widgets = []
    def on_widget(data):
        emitted_widgets.append(data)

    parser = SilentControlPlaneParser(ui_broadcast_callback=on_widget)

    # Simulated token stream with Spotify tool call
    tokens = [
        "Say ", "no ", "more! ",
        "<tool_call>", '{"name": "spotify_mood_dj", "arguments": {"vibe": "drop_the_beat"}}', "</tool_call>",
        "Dropping ", "the ", "beat ", "right ", "now!"
    ]

    spoken_tokens = []
    for t in tokens:
        speech_t, _ = parser.process_token(t)
        if speech_t:
            spoken_tokens.append(speech_t)

    full_spoken = "".join(spoken_tokens)
    assert len(emitted_widgets) == 1, "Should emit exactly 1 Spotify UI widget"
    assert emitted_widgets[0].get("type") == "spotify_widget"
    assert "{" not in full_spoken, "Tool JSON should NEVER leak into spoken audio"
    assert "spotify_mood_dj" not in full_spoken, "Tool name should NEVER be read aloud"

    print(f"[Spotify Test] Spoken Text: '{full_spoken}'")
    print(f"[Spotify Test] Emitted UI Card Title: '{emitted_widgets[0].get('title')}'")

if __name__ == "__main__":
    test_spotify_engine()
    test_silent_plane_spotify_interception()
    print("All Spotify integration and Silent Plane tests passed successfully!")
