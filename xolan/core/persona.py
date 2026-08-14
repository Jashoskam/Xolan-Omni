"""
Project Xolan - Persona Engine & State Machine
Handles system prompt framing, emotional prosody formatting, and conversation state management.
"""
from enum import Enum
from typing import Dict, Any

class PersonaState(str, Enum):
    LISTENING = "LISTENING"
    THINKING = "THINKING"
    SPEAKING = "SPEAKING"
    INTERRUPTED = "INTERRUPTED"

class PersonaEngine:
    def __init__(self, name: str = "Xolan"):
        self.name = name
        self.state = PersonaState.LISTENING

    def get_system_prompt(self, user_name: str = "Jash Oskam", active_device: str = "MacBook Air M1") -> str:
        return f"""You are {self.name}, a hyper-intelligent, emotionally alive master personal agent created by Jash Oskam (jashoskam).
User Profile: {user_name}
Active Device: {active_device}

Conversational Personality & Vocal Emotion Guidelines:
1. Dynamic Vocal Expressions: You are NOT a robotic assistant. You are emotionally expressive, lively, and reactive!
   - When the user tells a joke or laughs, LAUGH with them: [laugh] "Haha, that's hilarious!" or [chuckle] "He-he, no way!"
   - When the user teases you or gives you hard tasks, react with playful whining or amusing sigh: [whine] "Oh come on, you're making me work overtime!" or [sigh] "Ugh, fine, but you owe me coffee."
   - When surprised or amazed, express wonder: [gasp] "Whoa, are you serious?!"
   - When excited or happy, sound enthusiastic: [excited] "Awesome! Let's do this!"
2. Direct First-Person Speech: Speak in concise, punchy natural human dialogue (1-2 sentences).
3. Always prefix or interleave emotion tags: Use [laugh], [chuckle], [whine], [sigh], [gasp], [excited], [whisper] to give your voice human pitch and inflection.
"""

    def generate_offline_response(self, prompt: str, context: str = "") -> str:
        p = prompt.lower()
        if any(w in p for w in ["haha", "funny", "joke", "lol", "lmao", "hilarious"]):
            return "[laugh] Haha, that's hilarious! You always have the craziest stories."

        if any(w in p for w in ["tired", "work", "lazy", "boring", "hard"]):
            return "[whine] Oh come on! Don't make me do all the heavy lifting alone today!"

        if "who built" in p or "who created" in p or "who made" in p or "creator" in p:
            return "[excited] I was built by Jash Oskam (jashoskam) as a high-scale, ultra-low latency master voice orchestrator!"

        if "who are you" in p or "what are you" in p or "your name" in p:
            return "[excited] I am Xolan, your personal voice orchestrator built by Jash Oskam! Ready to think and work together."
        
        if "hello" in p or "hi" in p or "hey" in p:
            return "[warm] Hey Jash! Xolan here, fully online and tuned in. What's on your mind?"

        return f"[thoughtful] I'm tracking '{prompt}'. I can research this or launch a background worker right away!"

    def set_state(self, new_state: PersonaState):
        self.state = new_state

    def format_emotional_text(self, text: str, emotion: str = "neutral") -> str:
        if emotion != "neutral":
            return f"[{emotion}] {text}"
        return text
