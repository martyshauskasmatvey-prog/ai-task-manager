from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.core.ai import decompose_task
from app.core.storage import store

Status = Literal["todo", "in_progress", "done"]
Priority = Literal["low", "medium", "high", "critical"]


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=4000)
    priority: Priority | None = None
    auto_analyze: bool = False


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=4000)
    status: Status | None = None
    priority: Priority | None = None
    estimated_hours: float | None = Field(default=None, ge=0.1, le=1000)


class SubtaskToggle(BaseModel):
    done: bool


class AIAnalyzeRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=4000)


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    store.close()


app = FastAPI(title="AI Task Manager", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "version": "0.1.0"}


@app.get("/api/stats")
def stats() -> dict:
    return store.stats()


@app.get("/api/tasks")
def list_tasks(
    status: Status | None = Query(default=None),
    priority: Priority | None = Query(default=None),
) -> list[dict]:
    return store.list_tasks(status=status, priority=priority)


@app.post("/api/tasks", status_code=201)
def create_task(payload: TaskCreate) -> dict:
    priority = payload.priority or "medium"
    hours = None
    subtasks: list[str] = []
    if payload.auto_analyze:
        ai = decompose_task(payload.title, payload.description)
        if payload.priority is None:
            priority = ai["suggested_priority"]
        hours = ai["estimated_hours"]
        subtasks = ai["subtasks"]
    task = store.create_task(
        title=payload.title,
        description=payload.description,
        priority=priority,
        estimated_hours=hours,
    )
    if subtasks:
        task = store.add_subtasks(task["id"], subtasks) or task
    return task


@app.patch("/api/tasks/{task_id}")
def update_task(task_id: str, payload: TaskUpdate) -> dict:
    updated = store.update_task(task_id, payload.model_dump(exclude_none=True))
    if not updated:
        raise HTTPException(status_code=404, detail="Task not found")
    return updated


@app.delete("/api/tasks/{task_id}")
def delete_task(task_id: str) -> dict:
    if not store.delete_task(task_id):
        raise HTTPException(status_code=404, detail="Task not found")
    return {"deleted": task_id}


@app.post("/api/tasks/{task_id}/decompose")
def decompose_existing(task_id: str) -> dict:
    task = store.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    ai = decompose_task(task["title"], task["description"])
    store.update_task(
        task_id,
        {"priority": ai["suggested_priority"], "estimated_hours": ai["estimated_hours"]},
    )
    updated = store.add_subtasks(task_id, ai["subtasks"])
    return {"task": updated, "analysis": ai}


@app.patch("/api/subtasks/{subtask_id}")
def toggle_subtask(subtask_id: str, payload: SubtaskToggle) -> dict:
    if not store.toggle_subtask(subtask_id, payload.done):
        raise HTTPException(status_code=404, detail="Subtask not found")
    return {"id": subtask_id, "done": payload.done}


@app.post("/api/ai/analyze")
def ai_analyze(payload: AIAnalyzeRequest) -> dict:
    return decompose_task(payload.title, payload.description)
