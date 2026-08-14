"""
Unit Tests for Silent Control Plane Interception & Background Tool Execution
"""
from xolan.transport.silent_plane import SilentControlPlaneParser

def test_silent_control_plane_tool_interception():
    captured_ui_events = []
    def on_ui_event(data):
        captured_ui_events.append(data)

    parser = SilentControlPlaneParser(ui_broadcast_callback=on_ui_event)

    # Simulated token stream containing conversational text and a silent tool call
    tokens = [
        "Sure", " thing! ",
        "<tool_call>", '{"name": "fetch_weather", "arguments": {"city": "Tokyo"}}', "</tool_call>",
        "Checking", " Tokyo", " for you now."
    ]

    spoken_tokens = []
    for t in tokens:
        speech, tool_event = parser.process_token(t)
        if speech:
            spoken_tokens.append(speech)

    remaining = parser.flush()
    if remaining:
        spoken_tokens.append(remaining)

    full_spoken_text = "".join(spoken_tokens)

    # 1. Assert tool JSON was NEVER leaked into spoken text!
    assert "{" not in full_spoken_text
    assert "fetch_weather" not in full_spoken_text
    assert "<tool_call>" not in full_spoken_text

    # 2. Assert clean spoken text was preserved
    assert "Sure thing!" in full_spoken_text
    assert "Checking Tokyo" in full_spoken_text

    # 3. Assert UI widget was emitted
    assert len(captured_ui_events) == 1
    assert captured_ui_events[0].get("city") == "Tokyo"
    assert "temp" in captured_ui_events[0]

def test_silent_control_plane_stock_tool():
    captured_ui_events = []
    parser = SilentControlPlaneParser(ui_broadcast_callback=lambda d: captured_ui_events.append(d))

    tokens = [
        "Here's the latest market data. ",
        "<tool_call>", '{"name": "get_stock_quote", "arguments": {"symbol": "TSLA"}}', "</tool_call>",
        "Tesla is moving quickly today."
    ]

    spoken_tokens = []
    for t in tokens:
        speech, _ = parser.process_token(t)
        if speech:
            spoken_tokens.append(speech)

    full_spoken_text = "".join(spoken_tokens)
    assert "TSLA" not in full_spoken_text or "Tesla" in full_spoken_text
    assert len(captured_ui_events) == 1
    assert captured_ui_events[0].get("symbol") == "TSLA"

if __name__ == "__main__":
    test_silent_control_plane_tool_interception()
    test_silent_control_plane_stock_tool()
    print("All Silent Control Plane tests passed successfully!")
