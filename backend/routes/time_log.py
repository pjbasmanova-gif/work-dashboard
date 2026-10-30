"""Тайм-трекинг: старт/стоп таймера + выборка записей и сводка по клиентам."""
from __future__ import annotations

import sqlite3
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from ..db import get_db
from ..models import TimeLog, TimeLogStart

router = APIRouter(prefix="/api/time-log", tags=["time_log"])


@router.get("/active", response_model=Optional[TimeLog])
def active_timer(db: sqlite3.Connection = Depends(get_db)):
    """Текущий запущенный таймер (ended_at IS NULL), если есть."""
    row = db.execute(
        "SELECT * FROM time_log WHERE ended_at IS NULL ORDER BY started_at DESC LIMIT 1"
    ).fetchone()
    return dict(row) if row else None


@router.post("/start", response_model=TimeLog, status_code=201)
def start_timer(payload: TimeLogStart, db: sqlite3.Connection = Depends(get_db)):
    # один активный таймер за раз — предыдущий закрываем
    now = datetime.now().isoformat(timespec="seconds")
    db.execute("UPDATE time_log SET ended_at = ? WHERE ended_at IS NULL", (now,))
    cur = db.execute(
        "INSERT INTO time_log (task_id, client_id, started_at, note) VALUES (?, ?, ?, ?)",
        (payload.task_id, payload.client_id, now, payload.note),
    )
    db.commit()
    row = db.execute("SELECT * FROM time_log WHERE id = ?", (cur.lastrowid,)).fetchone()
    return dict(row)


@router.post("/{log_id}/stop", response_model=TimeLog)
def stop_timer(log_id: int, db: sqlite3.Connection = Depends(get_db)):
    db.execute(
        "UPDATE time_log SET ended_at = ? WHERE id = ? AND ended_at IS NULL",
        (datetime.now().isoformat(timespec="seconds"), log_id),
    )
    db.commit()
    row = db.execute("SELECT * FROM time_log WHERE id = ?", (log_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Запись не найдена")
    return dict(row)


@router.get("", response_model=List[TimeLog])
def list_logs(
    db: sqlite3.Connection = Depends(get_db),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    client_id: Optional[int] = Query(None),
):
    sql = "SELECT * FROM time_log WHERE 1=1"
    params: list = []
    if date_from:
        sql += " AND started_at >= ?"
        params.append(date_from)
    if date_to:
        sql += " AND started_at <= ?"
        params.append(date_to)
    if client_id is not None:
        sql += " AND client_id = ?"
        params.append(client_id)
    sql += " ORDER BY started_at DESC"
    rows = db.execute(sql, params).fetchall()
    return [dict(r) for r in rows]


@router.get("/summary")
def summary(
    db: sqlite3.Connection = Depends(get_db),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
):
    """Суммарное время по клиентам за период (в секундах и часах)."""
    sql = """
        SELECT client_id,
               SUM(strftime('%s', COALESCE(ended_at, 'now')) - strftime('%s', started_at)) AS seconds
        FROM time_log WHERE 1=1
    """
    params: list = []
    if date_from:
        sql += " AND started_at >= ?"
        params.append(date_from)
    if date_to:
        sql += " AND started_at <= ?"
        params.append(date_to)
    sql += " GROUP BY client_id"
    out = []
    for r in db.execute(sql, params).fetchall():
        secs = int(r["seconds"] or 0)
        out.append({"client_id": r["client_id"], "seconds": secs, "hours": round(secs / 3600, 2)})
    return out
