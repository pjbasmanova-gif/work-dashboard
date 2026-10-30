"""Pydantic-схемы запросов/ответов (Pydantic v2)."""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


# ---------- clients ----------
class ClientCreate(BaseModel):
    name: str
    color: str = "#6c8cff"
    platform: Optional[str] = None


class ClientUpdate(BaseModel):
    name: Optional[str] = None
    color: Optional[str] = None
    platform: Optional[str] = None


class Client(BaseModel):
    id: int
    name: str
    color: str
    platform: Optional[str] = None
    created_at: str


# ---------- tasks ----------
class TaskCreate(BaseModel):
    title: str
    client_id: Optional[int] = None
    date: Optional[str] = None       # YYYY-MM-DD
    deadline: Optional[str] = None   # ISO datetime
    repeat: str = "none"             # none|daily|weekdays|weekly


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    client_id: Optional[int] = None
    date: Optional[str] = None
    deadline: Optional[str] = None
    repeat: Optional[str] = None
    status: Optional[str] = None     # todo|done


class Task(BaseModel):
    id: int
    title: str
    client_id: Optional[int] = None
    date: Optional[str] = None
    deadline: Optional[str] = None
    repeat: str
    status: str
    created_at: str
    completed_at: Optional[str] = None
    template_id: Optional[int] = None


# ---------- time_log ----------
class TimeLogStart(BaseModel):
    client_id: Optional[int] = None
    task_id: Optional[int] = None
    note: Optional[str] = None


class TimeLog(BaseModel):
    id: int
    task_id: Optional[int] = None
    client_id: Optional[int] = None
    started_at: str
    ended_at: Optional[str] = None
    note: Optional[str] = None
