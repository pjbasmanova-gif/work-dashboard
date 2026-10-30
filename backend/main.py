"""FastAPI-приложение: REST для дашборда + отдача статики фронтенда."""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .db import init_db
from .routes import clients, tasks, time_log

app = FastAPI(title="Work Dashboard API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],          # личный инструмент; при деплое сузить до домена
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def _startup() -> None:
    init_db()


@app.get("/api/health")
def health():
    return {"status": "ok"}


app.include_router(clients.router)
app.include_router(tasks.router)
app.include_router(time_log.router)

# Статика фронтенда (если собрана). Монтируем последней, чтобы не перебить /api/*.
_frontend = Path(__file__).resolve().parent.parent / "frontend"
if _frontend.exists():
    app.mount("/", StaticFiles(directory=str(_frontend), html=True), name="frontend")
