"""
Project Xolan - Durable Background Task Manager
Fulfills Safeguard #5: Persists sub-agent task states to SQLite
so active work survives system restarts and RAM pressure.
"""
import json
import sqlite3
import time
import uuid
from enum import Enum
from typing import List, Dict, Any, Optional
from xolan.config import TASKS_DB_PATH

class TaskStatus(str, Enum):
    QUEUED = "QUEUED"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    NEEDS_USER_ATTENTION = "NEEDS_USER_ATTENTION"
    FAILED = "FAILED"

class TaskManager:
    def __init__(self, db_path: str = TASKS_DB_PATH):
        self.db_path = db_path
        self._shared_conn = None
        if self.db_path == ":memory:":
            self._shared_conn = sqlite3.connect(":memory:", check_same_thread=False)
            self._shared_conn.row_factory = sqlite3.Row
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        if self._shared_conn:
            return self._shared_conn
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _release_connection(self, conn: sqlite3.Connection):
        if not self._shared_conn and conn:
            conn.close()

    def close(self):
        if self._shared_conn:
            self._shared_conn.close()

    def _init_db(self):
        conn = self._get_connection()
        try:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS tasks (
                    task_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    description TEXT,
                    target_agent TEXT NOT NULL,
                    status TEXT NOT NULL,
                    result_json TEXT,
                    error_message TEXT,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
            """)
            conn.commit()
        finally:
            self._release_connection(conn)

    def create_task(self, title: str, description: str, target_agent: str) -> str:
        task_id = f"task-{uuid.uuid4().hex[:8]}"
        now = time.time()
        conn = self._get_connection()
        try:
            conn.execute(
                "INSERT INTO tasks (task_id, title, description, target_agent, status, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (task_id, title, description, target_agent, TaskStatus.QUEUED.value, now, now)
            )
            conn.commit()
        finally:
            self._release_connection(conn)
        return task_id

    def update_status(self, task_id: str, status: TaskStatus, result: Optional[Any] = None, error: Optional[str] = None):
        now = time.time()
        res_str = json.dumps(result) if result else None
        conn = self._get_connection()
        try:
            conn.execute(
                "UPDATE tasks SET status = ?, result_json = ?, error_message = ?, updated_at = ? WHERE task_id = ?",
                (status.value, res_str, error, now, task_id)
            )
            conn.commit()
        finally:
            self._release_connection(conn)

    def get_task(self, task_id: str) -> Optional[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.execute("SELECT * FROM tasks WHERE task_id = ?", (task_id,))
            row = cursor.fetchone()
            if row:
                t = dict(row)
                if t.get("result_json"):
                    try:
                        t["result"] = json.loads(t["result_json"])
                    except Exception:
                        t["result"] = t["result_json"]
                return t
            return None
        finally:
            self._release_connection(conn)

    def list_active_tasks(self) -> List[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                "SELECT * FROM tasks WHERE status IN (?, ?) ORDER BY updated_at DESC",
                (TaskStatus.QUEUED.value, TaskStatus.PROCESSING.value)
            )
            return [dict(r) for r in cursor.fetchall()]
        finally:
            self._release_connection(conn)

    def list_all_tasks(self, limit: int = 20) -> List[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.execute("SELECT * FROM tasks ORDER BY updated_at DESC LIMIT ?", (limit,))
            return [dict(r) for r in cursor.fetchall()]
        finally:
            self._release_connection(conn)
