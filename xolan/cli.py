"""
Project Xolan - Interactive CLI Client Terminal
Supports real-time text/voice simulation, memory inspection, and background task monitoring.
"""
import sys
import asyncio
from xolan.memory.store import MemoryStore
from xolan.router.tasks import TaskManager
from xolan.router.dispatcher import AgentDispatcher
from xolan.core.reflection import ReflectionEngine

def run_cli(hands_free: bool = False):
    print("=" * 65)
    print("      PROJECT XOLAN - VOICE & MULTI-AGENT MASTER TERMINAL")
    print("=" * 65)
    print("Commands:")
    print("  /memory  - View Xolan's long-term memory store")
    print("  /tasks   - View background sub-agent tasks")
    print("  /quit    - Exit Xolan Terminal")
    if hands_free:
        print("  [Mode: Hands-Free Voice Input Active 🎙️]")
    else:
        print("  [Mode: Interactive Text/Voice Terminal]")
    print("-" * 65)

    memory_store = MemoryStore()
    task_manager = TaskManager()
    dispatcher = AgentDispatcher(memory_store=memory_store, task_manager=task_manager)
    reflection = ReflectionEngine(memory_store=memory_store)

    session_id = "cli_session"

    from xolan.transport.voice_io import NativeAudioEngine
    from xolan.transport.mic_listener import HandsFreeMicListener

    audio_engine = NativeAudioEngine()
    mic_listener = HandsFreeMicListener() if hands_free else None

    while True:
        try:
            if hands_free and mic_listener and mic_listener.is_available():
                user_input = mic_listener.listen_speech_turn(on_barge_in=audio_engine.stop_speaking)
                if not user_input:
                    continue
                print(f"\n[🎙️ You Said] > {user_input}")
            else:
                user_input = input("\n[🎙️ You] > ").strip()
                if not user_input:
                    continue

            if user_input.lower() == "/quit":
                print("Shutting down Xolan session. Goodbye!")
                audio_engine.speak_text("Goodbye! Standing by whenever you need me.", block=True)
                break

            elif user_input.lower() == "/memory":
                print("\n--- Xolan Tri-Layer Memory Store ---")
                facts = memory_store.search_semantic(query_text="", top_k=5)
                if not facts:
                    print("No semantic facts recorded yet.")
                for f in facts:
                    print(f" • [{f['topic']}] {f['content']}")
                continue

            elif user_input.lower() == "/tasks":
                print("\n--- Xolan Sub-Agent Task Queue ---")
                all_tasks = task_manager.list_all_tasks(limit=5)
                if not all_tasks:
                    print("No active or past tasks found.")
                for t in all_tasks:
                    print(f" • Task [{t['task_id']}] ({t['target_agent']}) - Status: {t['status']} | {t['title']}")
                continue

            # Real-time Streaming Token & Neural Speech Pipeline
            print("[⚡ Xolan Streaming Token & Neural Audio...]")
            from xolan.transport.pipeline import SubSentenceTokenStreamer
            token_streamer = SubSentenceTokenStreamer(min_words=3)
            
            full_response_text = ""
            audio_engine.reset_interruption()

            sys.stdout.write("\n[🔊 Xolan] > ")
            sys.stdout.flush()

            for token in dispatcher.stream_turn_tokens(prompt=user_input, session_id=session_id):
                sys.stdout.write(token)
                sys.stdout.flush()
                full_response_text += token

                # Chunk to Neural TTS on clause boundaries asynchronously
                clause_chunk = token_streamer.push_token(token)
                if clause_chunk:
                    audio_engine.enqueue_clause(clause_chunk)

            # Flush final clause
            final_clause = token_streamer.flush()
            if final_clause:
                audio_engine.enqueue_clause(final_clause)

            # Wait until Xolan finishes speaking its full neural speech output out loud
            audio_engine.wait_until_done()
            print() # new line

            # Log completed turn to memory
            memory_store.log_turn(session_id=session_id, speaker="user", text=user_input)
            memory_store.log_turn(session_id=session_id, speaker="xolan", text=full_response_text)

            # Trigger background reflection pass
            reflection.run_reflection_pass(session_id=session_id)

        except KeyboardInterrupt:
            audio_engine.stop_speaking()
            print("\nSession interrupted. Exiting.")
            break
        except Exception as e:
            print(f"\n[Error] {e}")

if __name__ == "__main__":
    run_cli()
