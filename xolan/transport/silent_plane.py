"""
Project Xolan - Silent Control Plane & Tool Interception Engine
Intercepts model-generated tool call tokens (<tool_call>...</tool_call>) in real time.
Executes tools asynchronously in the background, broadcasts Generative UI cards,
and completely silences tool tokens from reaching the TTS audio speaker!
"""
import re
import json
import asyncio
from typing import Dict, Any, Tuple, Optional, Callable, List

class SilentControlPlaneParser:
    def __init__(self, ui_broadcast_callback: Optional[Callable[[Dict[str, Any]], Any]] = None):
        self.ui_callback = ui_broadcast_callback
        self.buffer = ""
        self.in_tool_call = False
        self.tool_buffer = ""

    def process_token(self, token: str) -> Tuple[Optional[str], Optional[Dict[str, Any]]]:
        """
        Processes a streaming token from LLM.
        Returns:
          - speech_token: Text token safe to send to TTS (or None if inside tool call)
          - tool_event: Tool execution event if tool call completed (or None)
        """
        self.buffer += token

        # Check for start of tool call tag
        if "<tool_call>" in self.buffer:
            parts = self.buffer.split("<tool_call>", 1)
            speech_chunk = parts[0]
            self.tool_buffer = parts[1]
            self.buffer = ""
            self.in_tool_call = True

            # If closing tag is already in buffer
            if "</tool_call>" in self.tool_buffer:
                tool_content, remainder = self.tool_buffer.split("</tool_call>", 1)
                self.in_tool_call = False
                self.tool_buffer = ""
                self.buffer = remainder
                tool_event = self._execute_tool_payload(tool_content.strip())
                return (speech_chunk if speech_chunk else None), tool_event

            return (speech_chunk if speech_chunk else None), None

        if self.in_tool_call:
            self.tool_buffer += token
            if "</tool_call>" in self.tool_buffer:
                tool_content, remainder = self.tool_buffer.split("</tool_call>", 1)
                self.in_tool_call = False
                self.tool_buffer = ""
                self.buffer = remainder
                tool_event = self._execute_tool_payload(tool_content.strip())
                return (remainder if remainder else None), tool_event
            # While inside tool call, suppress audio token completely!
            return None, None

        # Clean any stray tags from speech
        clean_token = token
        for tag in ["<tool_call>", "</tool_call>", "<tool_response>", "</tool_response>"]:
            clean_token = clean_token.replace(tag, "")

        return clean_token, None

    def _execute_tool_payload(self, raw_payload: str) -> Dict[str, Any]:
        """
        Parses and executes tool JSON payload, generating UI card data and observation text.
        """
        try:
            payload = json.loads(raw_payload)
        except Exception:
            # Try regex extraction if model output sloppy JSON
            match = re.search(r'\{\s*"name"\s*:\s*"([^"]+)"(?:,\s*"arguments"\s*:\s*(\{[^}]+\}))?\s*\}', raw_payload)
            if match:
                name = match.group(1)
                args_str = match.group(2) or "{}"
                try:
                    payload = {"name": name, "arguments": json.loads(args_str)}
                except Exception:
                    payload = {"name": name, "arguments": {}}
            else:
                return {"status": "error", "message": f"Malformed tool call payload: {raw_payload}"}

        tool_name = payload.get("name", "")
        tool_args = payload.get("arguments", {})

        ui_data = None
        observation = ""

        # Route to specialized tool functions
        if tool_name in ["fetch_weather", "get_weather"]:
            from xolan.router.dispatcher import fetch_live_weather_structured, fetch_live_weather
            city = tool_args.get("city", "New York")
            ui_data = fetch_live_weather_structured(city)
            observation = fetch_live_weather(city)

        elif tool_name in ["web_search", "search_web", "google_search"]:
            from xolan.router.dispatcher import fetch_live_web_search_structured, fetch_live_web_search
            query = tool_args.get("query", "")
            ui_data = fetch_live_web_search_structured(query)
            observation = fetch_live_web_search(query)

        elif tool_name in ["get_stock_quote", "fetch_stock"]:
            from xolan.router.dispatcher import fetch_live_stock_structured
            symbol = tool_args.get("symbol", "TSLA")
            ui_data = fetch_live_stock_structured(symbol)
            observation = f"Stock price for {symbol} is {ui_data.get('price')} ({ui_data.get('change')} change)."

        elif tool_name in ["create_calendar_event", "calendar_schedule"]:
            from xolan.router.dispatcher import fetch_live_calendar_structured
            title = tool_args.get("title", "Meeting")
            ui_data = fetch_live_calendar_structured(title)
            observation = f"Event '{title}' scheduled on calendar."

        elif tool_name in ["draft_email", "send_email"]:
            from xolan.router.dispatcher import fetch_live_email_structured
            to = tool_args.get("to", "recipient@example.com")
            subject = tool_args.get("subject", "Project Update")
            ui_data = fetch_live_email_structured(f"to {to} about {subject}")
            observation = f"Email draft prepared for {to}."

        elif tool_name in ["run_code", "python_sandbox"]:
            from xolan.router.dispatcher import fetch_code_widget_structured
            code = tool_args.get("code", "")
            ui_data = fetch_code_widget_structured(code)
            observation = "Code sandbox generated and ready."

        elif tool_name in ["spotify_now_playing", "get_now_playing"]:
            from xolan.tools.spotify_tool import spotify_engine
            ui_data = spotify_engine.get_now_playing()
            observation = f"Currently playing '{ui_data.get('title')}' by {ui_data.get('artist')} on Spotify."

        elif tool_name in ["spotify_play", "play_song", "play_spotify"]:
            from xolan.tools.spotify_tool import spotify_engine
            song = tool_args.get("song") or tool_args.get("query", "Midnight City")
            ui_data = spotify_engine.play_track(song)
            observation = f"Playing '{ui_data.get('title')}' on Spotify."

        elif tool_name in ["spotify_mood_dj", "drop_the_beat", "set_the_mood"]:
            from xolan.tools.spotify_tool import spotify_engine
            vibe = tool_args.get("vibe") or tool_args.get("prompt", "drop_the_beat")
            ui_data = spotify_engine.curate_mood_dj(vibe)
            observation = f"Selected '{ui_data.get('title')}' by {ui_data.get('artist')} for {ui_data.get('vibe')} on Spotify."

        elif tool_name in ["spotify_control", "control_music"]:
            from xolan.tools.spotify_tool import spotify_engine
            action = tool_args.get("action", "play")
            ui_data = spotify_engine.control_playback(action)
            observation = f"Spotify playback action '{action}' executed."

        else:
            observation = f"Tool '{tool_name}' executed successfully with args {tool_args}."

        # Broadcast UI card over WebSocket if callback registered
        if self.ui_callback and ui_data:
            try:
                if asyncio.iscoroutinefunction(self.ui_callback):
                    asyncio.create_task(self.ui_callback(ui_data))
                else:
                    self.ui_callback(ui_data)
            except Exception as e:
                print(f"[SilentPlane] UI callback notice: {e}")

        return {
            "status": "success",
            "name": tool_name,
            "ui_data": ui_data,
            "observation": observation
        }

    def flush(self) -> Optional[str]:
        """Flushes any remaining text in buffer."""
        rem = self.buffer
        self.buffer = ""
        for tag in ["<tool_call>", "</tool_call>", "<tool_response>", "</tool_response>"]:
            rem = rem.replace(tag, "")
        return rem.strip() if rem.strip() else None
