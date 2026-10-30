"""Тонкий клиент к FastAPI-бэкенду (единый источник правды для бота)."""
from __future__ import annotations

import os
from typing import List, Optional

import httpx

API_BASE = os.getenv("API_BASE", "http://127.0.0.1:8077")
_TIMEOUT = httpx.Timeout(15.0)


async def get_tasks(date: Optional[str] = None, status: Optional[str] = None) -> List[dict]:
    params = {}
    if date:
        params["date"] = date
    if status:
        params["status"] = status
    async with httpx.AsyncClient(base_url=API_BASE, timeout=_TIMEOUT) as c:
        r = await c.get("/api/tasks", params=params)
        r.raise_for_status()
        return r.json()


async def create_task(title: str, date: Optional[str] = None, client_id: Optional[int] = None) -> dict:
    async with httpx.AsyncClient(base_url=API_BASE, timeout=_TIMEOUT) as c:
        r = await c.post("/api/tasks", json={"title": title, "date": date, "client_id": client_id})
        r.raise_for_status()
        return r.json()


async def set_status(task_id: int, status: str) -> dict:
    async with httpx.AsyncClient(base_url=API_BASE, timeout=_TIMEOUT) as c:
        r = await c.patch(f"/api/tasks/{task_id}", json={"status": status})
        r.raise_for_status()
        return r.json()
