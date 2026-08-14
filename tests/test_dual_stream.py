"""
Unit Tests for DualTrackStreamOrchestrator:
Simultaneous Live Subtitles + Audio Synthesis + Silent Tool Interception
"""
import asyncio
from xolan.transport.dual_stream import DualTrackStreamOrchestrator

def test_dual_track_stream_turn():
    emitted_transcripts = []
    emitted_audio_chunks = []
    emitted_ui_widgets = []

    async def mock_tts(clause: str):
        return b"MOCK_MP3_AUDIO_BYTES_FOR_" + clause.encode("utf-8")

    def on_ui_widget(data):
        emitted_ui_widgets.append(data)

    orchestrator = DualTrackStreamOrchestrator(
        ui_broadcast_callback=on_ui_widget,
        tts_synthesizer=mock_tts
    )

    tokens = [
        "Sure ", "thing! ", "Let ", "me ", "check ", "that ", "for ", "you. ",
        "<tool_call>", '{"name": "fetch_weather", "arguments": {"city": "Berlin"}}', "</tool_call>",
        "Berlin ", "is ", "looking ", "great ", "today!"
    ]

    async def runner():
        async def mock_emitter(payload: dict):
            if payload.get("type") == "transcript":
                emitted_transcripts.append(payload.get("text"))
            elif payload.get("type") == "audio_chunk":
                emitted_audio_chunks.append(payload.get("text"))

        await orchestrator.stream_dual_track_turn(tokens, mock_emitter)

    asyncio.run(runner())

    # 1. Assert Live Transcripts were emitted word-by-word
    full_transcript = "".join(emitted_transcripts)
    assert "Sure thing!" in full_transcript
    assert "Berlin is looking great today!" in full_transcript

    # 2. Assert Silent Control Plane executed the tool and generated the UI widget
    assert len(emitted_ui_widgets) == 1
    assert emitted_ui_widgets[0].get("city") == "Berlin"
    assert "temp" in emitted_ui_widgets[0]

    # 3. Assert Audio Track NEVER spoke the tool JSON out loud!
    full_spoken_audio = " ".join(emitted_audio_chunks)
    assert "{" not in full_spoken_audio
    assert "fetch_weather" not in full_spoken_audio
    assert len(emitted_audio_chunks) > 0

    print("[Dual-Track Test] Live Word Transcripts:", len(emitted_transcripts))
    print("[Dual-Track Test] Synthesized Audio Chunks:", len(emitted_audio_chunks))
    print("[Dual-Track Test] Background Generative UI Widgets:", len(emitted_ui_widgets))

if __name__ == "__main__":
    test_dual_track_stream_turn()
    print("DualTrackStreamOrchestrator test passed successfully!")
