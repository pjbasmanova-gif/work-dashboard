"""CRUD по задачам + фильтры для видов «Сегодня» / «Неделя»."""
from __future__ import annotations

import sqlite3
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from ..db import get_db
from ..models import Task, TaskCreate, TaskUpdate
from ..recurrence import ensure_recurring

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


@router.get("", response_model=List[Task])
def list_tasks(
    db: sqlite3.Connection = Depends(get_db),
    date: Optional[str] = Query(None, description="YYYY-MM-DD — задачи на день"),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    client_id: Optional[int] = Query(None),
):
    # до-создать экземпляры повторов на запрашиваемый день/диапазон
    if date:
        ensure_recurring(db, date, date)
    elif date_from and date_to:
        ensure_recurring(db, date_from, date_to)

    sql = "SELECT * FROM tasks WHERE 1=1"
    params: list = []
    if date:
        sql += " AND date = ?"
        params.append(date)
    if date_from:
        sql += " AND date >= ?"
        params.append(date_from)
    if date_to:
        sql += " AND date <= ?"
        params.append(date_to)
    if status:
        sql += " AND status = ?"
        params.append(status)
    if client_id is not None:
        sql += " AND client_id = ?"
        params.append(client_id)
    sql += " ORDER BY (deadline IS NULL), deadline, id"
    rows = db.execute(sql, params).fetchall()
    return [dict(r) for r in rows]


@router.post("", response_model=Task, status_code=201)
def create_task(payload: TaskCreate, db: sqlite3.Connection = Depends(get_db)):
    cur = db.execute(
        """INSERT INTO tasks (title, client_id, date, deadline, repeat, status, created_at)
           VALUES (?, ?, ?, ?, ?, 'todo', ?)""",
        (
            payload.title,
            payload.client_id,
            payload.date,
            payload.deadline,
            payload.repeat,
            datetime.now().isoformat(timespec="seconds"),
        ),
    )
    db.commit()
    row = db.execute("SELECT * FROM tasks WHERE id = ?", (cur.lastrowid,)).fetchone()
    return dict(row)


@router.patch("/{task_id}", response_model=Task)
def update_task(task_id: int, payload: TaskUpdate, db: sqlite3.Connection = Depends(get_db)):
    fields = payload.model_dump(exclude_unset=True)
    if not fields:
        raise HTTPException(400, "Нет полей для обновления")
    # автоштамп выполнения при смене статуса
    if "status" in fields:
        fields["completed_at"] = (
            datetime.now().isoformat(timespec="seconds") if fields["status"] == "done" else None
        )
    sets = ", ".join(f"{k} = ?" for k in fields)
    db.execute(f"UPDATE tasks SET {sets} WHERE id = ?", (*fields.values(), task_id))
    db.commit()
    row = db.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Задача не найдена")
    return dict(row)


@router.delete("/{task_id}", status_code=204)
def delete_task(task_id: int, db: sqlite3.Connection = Depends(get_db)):
    db.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    db.commit()
