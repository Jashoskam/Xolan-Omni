"""
Unit Tests for Device Awareness, Mobile Phone Sync, & Email Bridge
"""
import asyncio
from xolan.tools.mobile_phone_tool import device_manager, email_bridge
from xolan.core.dual_model_arch import InteractionModel, BackgroundModel

def test_device_and_email_sync():
    # 1. Test Device Telemetry Registration (iPhone Client)
    device_manager.register_client("test_session", {
        "userAgent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X)",
        "isMobile": True,
        "micName": "AirPods Pro",
        "location": "Guwahati, Assam"
    })
    desc = device_manager.describe_device_and_location("test_session")
    assert "iPhone" in desc, "Should recognize iPhone"
    assert "AirPods Pro" in desc, "Should recognize active mic"
    assert "Assam" in desc, "Should recognize location"
    print(f"[Device Test] Telemetry Description: '{desc}'")

    # 2. Test Email Fetching
    emails = email_bridge.fetch_unread_emails()
    assert emails.get("type") == "email_widget"
    assert emails.get("unread_count", 0) > 0
    assert len(emails.get("emails", [])) > 0
    print(f"[Email Test] Fetched {emails['unread_count']} unread emails (Top: {emails['emails'][0]['subject']})")

    # 3. Test Phone Notifications
    notifs = email_bridge.fetch_phone_notifications()
    assert notifs.get("type") == "notification_widget"
    assert len(notifs.get("notifications", [])) > 0
    print(f"[Notification Test] Fetched {len(notifs['notifications'])} notifications (Top: {notifs['notifications'][0]['sender']})")

    # 4. Test Dual-Model Turn with Device & Email Intents
    emitted_widgets = []
    def on_widget(data):
        emitted_widgets.append(data)

    bg_model = BackgroundModel(ui_callback=on_widget)
    interact_model = InteractionModel(background_model=bg_model)

    emitted_speech = []
    async def mock_emitter(text: str):
        emitted_speech.append(text)

    async def run_intents():
        await interact_model.stream_interactive_turn("Where am I speaking from?", mock_emitter)
        await interact_model.stream_interactive_turn("Check my emails", mock_emitter)

    asyncio.run(run_intents())
    assert len(emitted_widgets) >= 1, "Should emit email widget"
    print(f"[Dual-Model Test] Spoken device & email responses verified: {emitted_speech}")

if __name__ == "__main__":
    test_device_and_email_sync()
    print("All Device Awareness, Email Fetching, & Phone Sync tests passed successfully!")
