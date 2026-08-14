"""
Project Xolan - Background Reflection & Self-Improvement Engine
Analyzes recent user-agent turns to distill long-term memory facts and user preference updates.
"""
from typing import List, Dict, Any
from xolan.memory.store import MemoryStore

class ReflectionEngine:
    def __init__(self, memory_store: MemoryStore):
        self.memory = memory_store

    def run_reflection_pass(self, session_id: str = "default_session") -> List[str]:
        """
        Scans recent turns for fact patterns ("my name is", "i prefer", "remember that", "my stack is")
        and saves them to semantic memory.
        """
        recent = self.memory.get_recent_episodes(session_id=session_id, limit=10)
        learned_facts = []

        for turn in recent:
            if turn["speaker"] == "user":
                text = turn["text"].lower()
                fact_keywords = ["remember", "my project", "my stack", "i live in", "my favorite", "my favourite", "i prefer", "i like", "i love", "my email", "my name"]
                if any(k in text for k in fact_keywords):
                    fact_content = turn["text"]
                    topic = "user_profile" if any(w in text for w in ["name", "live", "email"]) else "user_preference"
                    self.memory.store_fact(
                        topic=topic,
                        content=fact_content,
                        source="reflection_loop"
                    )
                    learned_facts.append(fact_content)

        return learned_facts
