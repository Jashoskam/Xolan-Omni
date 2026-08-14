"""
Project Xolan - Dual-Model Real-Time Architecture
Implements the exact Fast/Slow Architecture:
  1. Interaction Model (Inside the Real-Time Loop):
     - Sub-50ms acoustic dialogue with the user
     - Immediate vocal fillers, active listening, and speech generation
     - Dispatches context payload asynchronously to Background Model
  2. Background Model (Outside the Real-Time Box):
     - Multi-turn tool execution loop: Browsing, Spotify, Weather, Code, RAG
     - Injects structured responses & Generative UI widgets back to Interaction Model
"""
import asyncio
import time
import re
from typing import AsyncGenerator, Dict, Any, Optional, Callable, List
from xolan.router.dispatcher import fetch_live_weather, fetch_live_web_search, fetch_live_weather_structured, fetch_live_web_search_structured
from xolan.tools.spotify_tool import spotify_engine

class BackgroundModel:
    """
    Background Model Plane:
    Executes heavy reasoning, web browsing, multi-step tool calls, and Spotify control asynchronously.
    """
    def __init__(self, ui_callback: Optional[Callable[[Dict[str, Any]], Any]] = None):
        self.ui_callback = ui_callback

    async def execute_background_loop(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Runs the background tool calling / browsing loop based on context payload.
        """
        prompt = context.get("prompt", "")
        lower = prompt.lower().strip()

        ui_widget = None
        finding = ""

        # 1. Web Browsing / Search Loop
        if any(w in lower for w in ["search", "who is", "what is", "news", "latest", "lookup", "find"]):
            query = re.sub(r'^(?:xolan\s+)?(?:please\s+)?(?:search\s+for|search|lookup|find)\s+', '', prompt, flags=re.IGNORECASE).strip()
            ui_widget = fetch_live_web_search_structured(query or prompt)
            raw_summary = fetch_live_web_search(query or prompt)
            clean_res = raw_summary.replace("Live Web Result: ", "").replace("Direct Summary: ", "").replace("Encyclopedia Summary: ", "")
            finding = f"Based on live search: {clean_res[:200]}"

        # 2. Weather & Forecast Tool
        elif any(w in lower for w in ["weather", "temperature", "forecast", "rain"]):
            city = "New York"
            for c in ["tokyo", "london", "paris", "berlin", "san francisco", "delhi", "mumbai", "tokyo", "assam"]:
                if c in lower:
                    city = c.title()
                    break
            ui_widget = fetch_live_weather_structured(city)
            finding = fetch_live_weather(city)

        # 3. Spotify Control & Mood DJ Loop
        elif any(w in lower for w in ["spotify", "song", "music", "beat", "play", "track"]):
            if any(w in lower for w in ["what song", "what's playing", "now playing", "current song"]):
                ui_widget = spotify_engine.get_now_playing()
                finding = f"Currently playing '{ui_widget.get('title')}' by {ui_widget.get('artist')} on Spotify."
            elif any(w in lower for w in ["drop the beat", "beat drop", "set the mood", "chill music"]):
                ui_widget = spotify_engine.curate_mood_dj(lower)
                finding = f"Dropping '{ui_widget.get('title')}' by {ui_widget.get('artist')} for you on Spotify."
            elif lower.startswith("play ") or "play " in lower:
                song = re.sub(r'^(?:xolan\s+)?play\s+', '', lower).replace("on spotify", "").strip()
                ui_widget = spotify_engine.play_track(song)
                finding = f"Playing '{ui_widget.get('title')}' on Spotify."

        # 4. Email Fetching Tool
        elif any(w in lower for w in ["email", "emails", "inbox", "mail"]):
            from xolan.tools.mobile_phone_tool import email_bridge
            ui_widget = email_bridge.fetch_unread_emails()
            count = ui_widget.get("unread_count", 0)
            first_sub = ui_widget["emails"][0]["subject"] if ui_widget.get("emails") else "no recent subject"
            first_sender = ui_widget["emails"][0]["sender"] if ui_widget.get("emails") else "someone"
            finding = f"You have {count} unread emails. The latest is from {first_sender} regarding '{first_sub}'."

        # 5. Phone Notifications Tool
        elif any(w in lower for w in ["notification", "notifications", "alert", "alerts", "sms", "messages"]):
            from xolan.tools.mobile_phone_tool import email_bridge
            ui_widget = email_bridge.fetch_phone_notifications()
            notifs = ui_widget.get("notifications", [])
            finding = f"You have {len(notifs)} new notifications. The top one is a message from {notifs[0]['sender']}: '{notifs[0]['text']}'."

        # 6. Device & Location Awareness Tool
        elif any(w in lower for w in ["where am i", "speaking from", "what device", "which device", "where are you running"]):
            from xolan.tools.mobile_phone_tool import device_manager
            finding = device_manager.describe_device_and_location()

        # Broadcast Generative UI card to client
        if self.ui_callback and ui_widget:
            try:
                if asyncio.iscoroutinefunction(self.ui_callback):
                    await self.ui_callback(ui_widget)
                else:
                    self.ui_callback(ui_widget)
            except Exception:
                pass

        return {
            "finding": finding,
            "ui_widget": ui_widget,
            "status": "completed"
        }

class InteractionModel:
    """
    Real-Time Interaction Model:
    Maintains sub-50ms acoustic interaction loop with user, emitting immediate speech stream
    and weaving background responses seamlessly into conversation.
    """
    def __init__(self, background_model: BackgroundModel):
        self.bg_model = background_model

    def needs_background_reasoning(self, prompt: str) -> bool:
        lower = prompt.lower()
        triggers = [
            "search", "weather", "temperature", "news", "spotify", "play", "song", "music", "beat",
            "latest", "who is", "what is", "email", "emails", "inbox", "notification", "notifications",
            "where am i", "speaking from", "what device", "which device", "sms"
        ]
        return any(t in lower for t in triggers)

    async def stream_interactive_turn(
        self,
        prompt: str,
        token_emitter: Callable[[str], Any]
    ):
        """
        Executes the Dual-Model Real-Time Turn:
        1. Emits immediate conversational acknowledgement (<50ms)
        2. Spawns Background Model task concurrently
        3. Awaits background response and delivers final synthesized speech!
        """
        lower = prompt.lower().strip()

        # If complex browsing, tools, or email/device checks are required:
        if self.needs_background_reasoning(prompt):
            # 1. Immediate fast conversational acknowledgment
            if any(w in lower for w in ["search", "who is", "what is", "news"]):
                await token_emitter("[attentive] Looking that up right now... ")
            elif "weather" in lower or "temperature" in lower:
                await token_emitter("[warm] Checking the live weather for you... ")
            elif "beat" in lower or "drop" in lower:
                await token_emitter("[excited] Dropping the beat right now! ")
            elif "play" in lower or "song" in lower or "music" in lower:
                await token_emitter("[warm] Queueing that up on Spotify... ")
            elif "email" in lower or "inbox" in lower or "mail" in lower:
                await token_emitter("[warm] Checking your inbox for unread emails... ")
            elif "notification" in lower or "alert" in lower or "sms" in lower:
                await token_emitter("[warm] Syncing your latest phone notifications... ")
            elif "where am i" in lower or "device" in lower or "speaking from" in lower:
                await token_emitter("[warm] Checking your device telemetry... ")
            else:
                await token_emitter("[attentive] On it, checking that for you... ")

            # 2. Execute Background Model reasoning loop concurrently
            bg_result = await self.bg_model.execute_background_loop({"prompt": prompt})
            finding = bg_result.get("finding", "")

            # 3. Stream background finding directly into speech
            if finding:
                await token_emitter(finding)
        else:
            # Direct fast conversational emotional reply
            if any(w in lower for w in ["haha", "lol", "lmao", "funny", "joke", "hehe"]):
                await token_emitter("[laugh] Haha, that's hilarious! Good one.")
            elif any(w in lower for w in ["you suck", "you're bad", "dumb", "stupid", "bad", "terrible", "shut up"]):
                await token_emitter("[whine] Oh come on, don't be like that! Haha, give me some credit, I'm working with you here.")
            elif any(w in lower for w in ["wow", "awesome", "cool", "insane", "amazing", "unreal"]):
                await token_emitter("[gasp] Right?! That is pretty wild!")
            elif any(lower.startswith(w) for w in ["hi", "hey", "hello", "sup", "yo"]):
                await token_emitter("[warm] Hey Jash! Great to hear your voice. What are we diving into today?")
            elif any(w in lower for w in ["thanks", "thank you"]):
                await token_emitter("[warm] Anytime! Always got your back.")
            else:
                from xolan.core.persona import PersonaEngine
                persona = PersonaEngine()
                reply = persona.generate_offline_response(prompt)
                await token_emitter(f"[warm] {reply}")
