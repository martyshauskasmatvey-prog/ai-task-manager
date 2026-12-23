"""SQLite-хранилище задач и подзадач (WAL)."""

from __future__ import annotations

import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class TaskStore:
    def __init__(self, db_path: Path | str = "data/tasks.db") -> None:
        path = Path(db_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(str(path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        with self._lock:
            self._conn.execute("PRAGMA journal_mode=WAL")
            self._conn.execute("PRAGMA foreign_keys=ON")
            self._conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'todo',
                    priority TEXT NOT NULL DEFAULT 'medium',
                    estimated_hours REAL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS subtasks (
                    id TEXT PRIMARY KEY,
                    task_id TEXT NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
                    title TEXT NOT NULL,
                    done INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                );
                """
            )
            self._conn.commit()

    def _hydrate(self, row: sqlite3.Row) -> dict:
        item = dict(row)
        subs = self._conn.execute(
            "SELECT id, task_id, title, done, created_at FROM subtasks"
            " WHERE task_id = ? ORDER BY created_at, id",
            (item["id"],),
        ).fetchall()
        item["subtasks"] = [{**dict(s), "done": bool(s["done"])} for s in subs]
        return item

    def list_tasks(self, status: str | None = None, priority: str | None = None) -> list[dict]:
        clauses: list[str] = []
        params: list[str] = []
        if status:
            clauses.append("status = ?")
            params.append(status)
        if priority:
            clauses.append("priority = ?")
            params.append(priority)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._lock:
            rows = self._conn.execute(
                f"SELECT * FROM tasks {where} ORDER BY created_at DESC", params
            ).fetchall()
            return [self._hydrate(r) for r in rows]

    def get_task(self, task_id: str) -> dict | None:
        with self._lock:
            row = self._conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
            return self._hydrate(row) if row else None

    def create_task(
        self, title: str, description: str = "", priority: str = "medium",
        status: str = "todo", estimated_hours: float | None = None,
    ) -> dict:
        tid = str(uuid4())
        now = utc_now()
        with self._lock:
            self._conn.execute(
                "INSERT INTO tasks (id, title, description, status, priority, estimated_hours, created_at, updated_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (tid, title, description, status, priority, estimated_hours, now, now),
            )
            self._conn.commit()
            return self.get_task(tid)  # type: ignore[return-value]

    def update_task(self, task_id: str, fields: dict) -> dict | None:
        allowed = {"title", "description", "status", "priority", "estimated_hours"}
        updates = {k: v for k, v in fields.items() if k in allowed and v is not None}
        if not updates:
            return self.get_task(task_id)
        updates["updated_at"] = utc_now()
        set_sql = ", ".join(f"{k} = ?" for k in updates)
        with self._lock:
            cur = self._conn.execute(
                f"UPDATE tasks SET {set_sql} WHERE id = ?",
                [*updates.values(), task_id],
            )
            self._conn.commit()
            if cur.rowcount == 0:
                return None
            return self.get_task(task_id)

    def delete_task(self, task_id: str) -> bool:
        with self._lock:
            cur = self._conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
            self._conn.commit()
            return cur.rowcount > 0

    def add_subtasks(self, task_id: str, titles: list[str]) -> dict | None:
        with self._lock:
            if not self.get_task(task_id):
                return None
            now = utc_now()
            for title in titles:
                self._conn.execute(
                    "INSERT INTO subtasks (id, task_id, title, done, created_at) VALUES (?, ?, ?, 0, ?)",
                    (str(uuid4()), task_id, title, now),
                )
            self._conn.execute(
                "UPDATE tasks SET updated_at = ? WHERE id = ?", (now, task_id)
            )
            self._conn.commit()
            return self.get_task(task_id)

    def toggle_subtask(self, subtask_id: str, done: bool) -> bool:
        with self._lock:
            cur = self._conn.execute(
                "UPDATE subtasks SET done = ? WHERE id = ?", (1 if done else 0, subtask_id)
            )
            self._conn.commit()
            return cur.rowcount > 0

    def stats(self) -> dict:
        with self._lock:
            rows = self._conn.execute("SELECT status, priority FROM tasks").fetchall()
            by_status = {"todo": 0, "in_progress": 0, "done": 0}
            by_priority = {"low": 0, "medium": 0, "high": 0, "critical": 0}
            for r in rows:
                by_status[r["status"]] = by_status.get(r["status"], 0) + 1
                by_priority[r["priority"]] = by_priority.get(r["priority"], 0) + 1
            return {"total": len(rows), "by_status": by_status, "by_priority": by_priority}

    def close(self) -> None:
        with self._lock:
            self._conn.close()


store = TaskStore()
