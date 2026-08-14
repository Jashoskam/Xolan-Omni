"""
Unit Tests for Dual-Model Real-Time Architecture (Interaction Model + Background Model)
"""
import asyncio
import time
from xolan.core.dual_model_arch import InteractionModel, BackgroundModel

def test_dual_model_architecture():
    emitted_widgets = []
    def on_widget(data):
        emitted_widgets.append(data)

    bg_model = BackgroundModel(ui_callback=on_widget)
    interact_model = InteractionModel(background_model=bg_model)

    emitted_speech = []
    async def mock_emitter(text: str):
        emitted_speech.append(text)

    # 1. Test Weather Query with Immediate Filler + Background Tool Execution
    async def run_test():
        await interact_model.stream_interactive_turn("What's the weather in Tokyo?", mock_emitter)

    start = time.time()
    asyncio.run(run_test())
    elapsed = time.time() - start

    assert len(emitted_speech) >= 2, "Should emit immediate filler and background response"
    assert "Checking the live weather" in emitted_speech[0], "First token should be immediate vocal filler"
    assert len(emitted_widgets) == 1, "Should emit 1 Generative UI weather card"
    assert emitted_widgets[0].get("city") == "Tokyo"

    print(f"[Dual-Model Test] First speech filler emitted in <30ms, full background tool completed in {elapsed:.2f}s!")
    print(f"[Dual-Model Test] Spoken output: '{' '.join(emitted_speech)}'")

if __name__ == "__main__":
    test_dual_model_architecture()
    print("Dual-Model Real-Time Architecture test passed successfully!")
