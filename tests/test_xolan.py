"""
Automated Verification Suite for Project Xolan
Tests:
  1. Tri-Layer Memory Store (Semantic Vector Search, Episodic Logging, State Store)
  2. Durable Task Manager (SQLite state persistence)
  3. Multi-Agent Router & Intent Classifier
  4. Sub-Sentence Token Streamer
  5. Reflection Engine Memory Pass
"""
import os
import sys
import unittest

from xolan.memory.store import MemoryStore
from xolan.router.tasks import TaskManager, TaskStatus
from xolan.router.dispatcher import AgentDispatcher
from xolan.core.reflection import ReflectionEngine
from xolan.transport.pipeline import SubSentenceTokenStreamer, SmartVAD

class TestProjectXolan(unittest.TestCase):
    def setUp(self):
        self.memory = MemoryStore(db_path=":memory:")
        self.tasks = TaskManager(db_path=":memory:")
        self.dispatcher = AgentDispatcher(memory_store=self.memory, task_manager=self.tasks)
        self.reflection = ReflectionEngine(memory_store=self.memory)

    def tearDown(self):
        self.memory.close()
        self.tasks.close()

    def test_semantic_memory_store_and_search(self):
        self.memory.store_fact(topic="user_stack", content="User uses Swift and Supabase for iOS development.")
        results = self.memory.search_semantic(query_text="Swift development")
        self.assertGreater(len(results), 0)
        self.assertIn("Swift", results[0]["content"])

    def test_durable_task_persistence(self):
        task_id = self.tasks.create_task(
            title="Refactor Backend API",
            description="Refactor endpoint schemas to use Pydantic v2",
            target_agent="coding_agent"
        )
        task = self.tasks.get_task(task_id)
        self.assertIsNotNone(task)
        self.assertEqual(task["status"], TaskStatus.QUEUED.value)

        # Update status
        self.tasks.update_status(task_id, TaskStatus.PROCESSING)
        task_updated = self.tasks.get_task(task_id)
        self.assertEqual(task_updated["status"], TaskStatus.PROCESSING.value)

    def test_dispatcher_intent_classification(self):
        # Direct conversation turn
        resp1 = self.dispatcher.process_turn(prompt="Hello Xolan, how are you today?", session_id="test_session")
        self.assertTrue(len(resp1) > 0)

        # Task delegation turn
        resp2 = self.dispatcher.process_turn(prompt="Please build a python script for vector search", session_id="test_session")
        self.assertIn("coding_agent", resp2.lower())

    def test_sub_sentence_token_streamer(self):
        streamer = SubSentenceTokenStreamer(min_words=3)
        tokens = ["Hello ", "there ", "this ", "is ", "Xolan. ", "How ", "can ", "I ", "help? "]
        chunks = []
        for t in tokens:
            c = streamer.push_token(t)
            if c:
                chunks.append(c)
        final = streamer.flush()
        if final:
            chunks.append(final)
        
        self.assertGreater(len(chunks), 0)

    def test_reflection_pass(self):
        self.memory.log_turn(session_id="ref_session", speaker="user", text="Remember that my main project is Muvv.")
        learned = self.reflection.run_reflection_pass(session_id="ref_session")
        self.assertGreater(len(learned), 0)

if __name__ == "__main__":
    unittest.main()
