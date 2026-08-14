"""
Project Xolan - Unified Single-LLM REST & WebSocket Gateway
Exposes:
  - GET  /v1/models
  - POST /v1/chat/completions (OpenAI SDK compatible)
  - WS   /v1/realtime (Real-time voice & event stream)
  - GET  /v1/memory (Inspect tri-layer context memory)
  - GET  /v1/tasks (Inspect background sub-agent tasks)
"""
import time
import os
import json
import asyncio
import threading
import torch
import numpy as np
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from pydantic import BaseModel
from typing import List, Dict, Any, Optional

from xolan.memory.store import MemoryStore
from xolan.router.tasks import TaskManager
from xolan.router.dispatcher import AgentDispatcher
from xolan.core.reflection import ReflectionEngine

from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(title="Project Xolan - Unified Single-LLM Gateway", version="0.1.0")

# System Singleton Instances
memory_store = MemoryStore()
task_manager = TaskManager()
agent_dispatcher = AgentDispatcher(memory_store=memory_store, task_manager=task_manager)
reflection_engine = ReflectionEngine(memory_store=memory_store)

class ChatMessage(BaseModel):
    role: str
    content: str

class ChatCompletionRequest(BaseModel):
    model: Optional[str] = "xolan-master"
    messages: List[ChatMessage]
    stream: Optional[bool] = False

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

@app.get("/", response_class=HTMLResponse)
def read_root():
    index_path = STATIC_DIR / "index.html"
    if index_path.exists():
        with open(index_path, "r", encoding="utf-8") as f:
            return f.read()
    return {
        "system": "Project Xolan Master Agent",
        "status": "online",
        "memory_db": memory_store.db_path,
        "tasks_db": task_manager.db_path
    }

@app.get("/v1/models")
def list_models():
    return {
        "object": "list",
        "data": [
            {
                "id": "xolan-master",
                "object": "model",
                "created": int(time.time()),
                "owned_by": "project-xolan"
            }
        ]
    }

active_websockets: List[WebSocket] = []

class NotificationRequest(BaseModel):
    text: str
    delay_seconds: Optional[int] = 0

@app.post("/v1/notify")
async def schedule_proactive_notification(req: NotificationRequest):
    """
    Schedules a proactive spoken voice notification and UI alert pushed over WebSocket.
    """
    async def delayed_broadcast():
        if req.delay_seconds > 0:
            await asyncio.sleep(req.delay_seconds)
        audio_bytes = await synthesize_clause_mp3(req.text)
        audio_b64 = base64.b64encode(audio_bytes).decode('utf-8') if audio_bytes else ""
        payload = {
            "type": "notification",
            "title": "Proactive Orchestrator Alert",
            "text": req.text,
            "audio": audio_b64
        }
        for ws in list(active_websockets):
            try:
                await ws.send_json(payload)
            except Exception:
                pass

    asyncio.create_task(delayed_broadcast())
    return {"status": "scheduled", "text": req.text, "delay": req.delay_seconds}

from xolan.transport.webrtc_gateway import WebRTCSessionManager
webrtc_manager = WebRTCSessionManager()

class WebRTCOfferRequest(BaseModel):
    sdp: str
    session_id: Optional[str] = "webrtc_session"

@app.post("/v1/webrtc/offer")
async def webrtc_offer(req: WebRTCOfferRequest):
    """
    WebRTC low-latency audio signaling endpoint (SDP Offer/Answer negotiation over UDP).
    """
    return await webrtc_manager.handle_sdp_offer(sdp_offer=req.sdp, session_id=req.session_id)

@app.get("/v1/spotify/now-playing")
def spotify_now_playing():
    from xolan.tools.spotify_tool import spotify_engine
    return spotify_engine.get_now_playing()

@app.post("/v1/spotify/play")
def spotify_play(query: str = "Midnight City"):
    from xolan.tools.spotify_tool import spotify_engine
    return spotify_engine.play_track(query)

@app.post("/v1/spotify/mood")
def spotify_mood(vibe: str = "drop_the_beat"):
    from xolan.tools.spotify_tool import spotify_engine
    return spotify_engine.curate_mood_dj(vibe)

@app.post("/v1/spotify/control")
def spotify_control(action: str = "play"):
    from xolan.tools.spotify_tool import spotify_engine
    return spotify_engine.control_playback(action)

@app.get("/v1/system/network-info")
def get_network_info():
    from xolan.tools.mobile_phone_tool import device_manager
    lan_ip = device_manager.get_local_lan_ip()
    return {
        "lan_ip": lan_ip,
        "port": 8888,
        "lan_url": f"http://{lan_ip}:8888"
    }

@app.get("/v1/emails/unread")
def get_unread_emails():
    from xolan.tools.mobile_phone_tool import email_bridge
    return email_bridge.fetch_unread_emails()

@app.get("/v1/notifications/unread")
def get_phone_notifications():
    from xolan.tools.mobile_phone_tool import email_bridge
    return email_bridge.fetch_phone_notifications()

@app.post("/v1/chat/completions")
def chat_completions(req: ChatCompletionRequest):
    last_msg = req.messages[-1].content if req.messages else ""
    response_text = agent_dispatcher.process_turn(prompt=last_msg, session_id="api_session")

    # Run background reflection pass to distill learnings
    reflection_engine.run_reflection_pass(session_id="api_session")

    return {
        "id": f"chatcmpl-xolan-{int(time.time())}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": req.model or "xolan-master",
        "choices": [
            {
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": response_text
                },
                "finish_reason": "stop"
            }
        ]
    }

from fastapi.responses import HTMLResponse, FileResponse
import edge_tts
import tempfile

from xolan.transport.attentive_listener import format_human_prosody, AttentiveListenerEngine

attentive_listener = AttentiveListenerEngine()

@app.post("/v1/tts")
@app.get("/v1/tts")
@app.get("/api/tts")
@app.post("/api/tts")
async def generate_tts(req: Optional[TTSRequest] = None, text: Optional[str] = None, voice: Optional[str] = "en-US-JennyNeural"):
    raw_text = req.text if req and req.text else (text or "Hello Jash, I am Xolan.")
    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp_file:
        tmp_path = tmp_file.name

    clean_text, pitch, rate, volume = format_human_prosody(raw_text)
    communicate = edge_tts.Communicate(clean_text or "Hello Jash", voice or "en-US-JennyNeural", rate=rate, pitch=pitch, volume=volume)
    await communicate.save(tmp_path)
    return FileResponse(tmp_path, media_type="audio/mpeg", filename="speech.mp3")

@app.get("/v1/backchannel")
def get_attentive_backchannel(interim: str = "", pause_ms: int = 600):
    """
    Evaluates live speech semantics and returns natural contextual human interjections
    ('haha yeah!', 'oh wow!', 'mm-hmm...', 'go on...')
    """
    cue = attentive_listener.evaluate_conversational_cue(interim, pause_ms)
    return {"cue": cue}

@app.get("/v1/memory")
def get_memory_snapshot():
    recent_episodes = memory_store.get_recent_episodes(limit=10)
    facts = memory_store.search_semantic(query_text="", top_k=10)
    return {
        "recent_turns": recent_episodes,
        "semantic_facts": facts
    }

@app.get("/v1/tasks")
def get_tasks_snapshot():
    return {
        "active_tasks": task_manager.list_active_tasks(),
        "all_tasks": task_manager.list_all_tasks(limit=10)
    }

import base64
from xolan.transport.pipeline import SubSentenceTokenStreamer

async def synthesize_clause_mp3(text: str, voice: str = "en-US-JennyNeural") -> bytes:
    clean_text, pitch, rate, volume = format_human_prosody(text)
    if not clean_text:
        return b""
    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp_file:
        tmp_path = tmp_file.name

    try:
        communicate = edge_tts.Communicate(clean_text, voice, rate=rate, pitch=pitch, volume=volume)
        await communicate.save(tmp_path)
        with open(tmp_path, "rb") as f:
            data = f.read()
        return data
    except Exception:
        return b""
    finally:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except Exception:
                pass

from xolan.transport.snac_codec import SNACAudioCodec

snac_codec = SNACAudioCodec()

@app.websocket("/ws/s2s")
async def websocket_s2s(ws: WebSocket):
    """
    Native Speech-to-Speech (S2S) Binary PCM & Neural Audio Token WebSocket Endpoint
    Streams raw 16kHz PCM audio frames, encodes via SNAC, and generates S2S tokens.
    """
    await ws.accept()
    fact_count = memory_store.count_facts()
    await ws.send_json({"type": "session_ready", "memory_facts": fact_count, "engine": "xolan-s2s-e2b"})

    SESSION_ID = "s2s_session"
from xolan.transport.silent_plane import SilentControlPlaneParser
from xolan.transport.s2s_stream import S2SSessionManager

s2s_manager = S2SSessionManager()

@app.websocket("/ws/s2s")
async def websocket_s2s(ws: WebSocket):
    """
    Native Full-Duplex S2S Binary Audio Gateway.
    Processes raw PCM audio frames with SNAC neural codec on Apple Silicon MPS GPU.
    """
    await ws.accept()
    await ws.send_json({"type": "s2s_ready", "sample_rate": 24000, "codec": "snac_24khz_mps"})

    try:
        while True:
            msg = await ws.receive()
            if "bytes" in msg and msg["bytes"]:
                pcm_data = msg["bytes"]
                output_bytes, stats = s2s_manager.process_incoming_frame(pcm_data)
                # Send reconstructed/synthesized binary audio frame back to client
                if output_bytes:
                    await ws.send_bytes(output_bytes)
            elif "text" in msg and msg["text"]:
                event = json.loads(msg["text"])
                if event.get("type") == "ping":
                    await ws.send_json({"type": "pong"})
    except (WebSocketDisconnect, Exception):
        pass

@app.websocket("/ws/chat")
@app.websocket("/v1/realtime")
async def websocket_realtime(ws: WebSocket):
    await ws.accept()
    active_websockets.append(ws)
    await ws.send_json({"type": "think_start"})

    # Send session_ready with memory fact count so frontend can show recall status
    fact_count = memory_store.count_facts()
    await ws.send_json({"type": "session_ready", "memory_facts": fact_count})

    SESSION_ID = "ws_session"
    cancelled = asyncio.Event()  # Set to True to abort active generation
    prompt_queue = asyncio.Queue()
    active_orchestrator = None

    async def receive_loop():
        """Single consolidated receiver for all incoming client WebSocket events."""
        nonlocal cancelled, active_orchestrator
        try:
            while True:
                raw = await ws.receive_text()
                event = json.loads(raw)
                msg_type = event.get("type")

                if msg_type == "barge_in":
                    cancelled.set()
                    if active_orchestrator:
                        active_orchestrator.cancel()
                elif msg_type == "client_handshake":
                    from xolan.tools.mobile_phone_tool import device_manager
                    device_manager.register_client(SESSION_ID, event.get("client_info", {}))
                    print(f"[Device Manager] Registered client: {device_manager.describe_device_and_location(SESSION_ID)}")
                else:
                    prompt = event.get("prompt") or event.get("text") or event.get("item", {}).get("content", "")
                    if prompt:
                        await prompt_queue.put(prompt)
        except (WebSocketDisconnect, Exception):
            cancelled.set()
            if active_orchestrator:
                active_orchestrator.cancel()

    # Start the single receiver task
    recv_task = asyncio.create_task(receive_loop())

    async def broadcast_ui_widget(data: dict):
        """Asynchronous callback to broadcast Generative UI widgets from Silent Control Plane."""
        try:
            await ws.send_json({"type": "ui_widget", "data": data})
        except Exception:
            pass

    try:
        while True:
            # Wait for next prompt from prompt_queue
            prompt = await prompt_queue.get()

            # Reset cancellation flag for this new turn
            cancelled.clear()

            from xolan.core.dual_model_arch import InteractionModel, BackgroundModel
            bg_model = BackgroundModel(ui_callback=broadcast_ui_widget)
            interact_model = InteractionModel(background_model=bg_model)

            from xolan.transport.pipeline import SubSentenceTokenStreamer
            token_streamer = SubSentenceTokenStreamer(min_words=5)

            async def emit_token(token_chunk: str):
                if cancelled.is_set():
                    return
                # 1. Real-time text subtitle transcription
                await ws.send_json({"type": "response", "content": token_chunk})
                
                # 2. Audio chunk synthesis
                clause = token_streamer.push_token(token_chunk)
                if clause and not cancelled.is_set():
                    audio_bytes = await synthesize_clause_mp3(clause)
                    if audio_bytes and not cancelled.is_set():
                        audio_b64 = base64.b64encode(audio_bytes).decode('utf-8')
                        await ws.send_json({"type": "audio_chunk", "audio": audio_b64, "text": clause})

            # Stream turn through Interaction Model
            await interact_model.stream_interactive_turn(prompt, emit_token)

            # Flush final speech clause
            if not cancelled.is_set():
                final_clause = token_streamer.flush()
                if final_clause:
                    audio_bytes = await synthesize_clause_mp3(final_clause)
                    if audio_bytes and not cancelled.is_set():
                        audio_b64 = base64.b64encode(audio_bytes).decode('utf-8')
                        await ws.send_json({"type": "audio_chunk", "audio": audio_b64, "text": final_clause})

            if not cancelled.is_set():
                await ws.send_json({"type": "complete"})

            # Run reflection engine in background to distill long-term facts
            threading.Thread(target=reflection_engine.run_reflection_pass, args=(SESSION_ID,), daemon=True).start()

    except WebSocketDisconnect:
        recv_task.cancel()
        if ws in active_websockets:
            active_websockets.remove(ws)
        memory_store.save_session_snapshot(session_id=SESSION_ID, user_id="jash_default")
    except Exception:
        recv_task.cancel()
        if ws in active_websockets:
            active_websockets.remove(ws)
        memory_store.save_session_snapshot(session_id=SESSION_ID, user_id="jash_default")

