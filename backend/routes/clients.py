"""CRUD по клиентам."""
from __future__ import annotations

import sqlite3
from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, HTTPException

from ..db import get_db
from ..models import Client, ClientCreate, ClientUpdate

router = APIRouter(prefix="/api/clients", tags=["clients"])


@router.get("", response_model=List[Client])
def list_clients(db: sqlite3.Connection = Depends(get_db)):
    rows = db.execute("SELECT * FROM clients ORDER BY name COLLATE NOCASE").fetchall()
    return [dict(r) for r in rows]


@router.post("", response_model=Client, status_code=201)
def create_client(payload: ClientCreate, db: sqlite3.Connection = Depends(get_db)):
    cur = db.execute(
        "INSERT INTO clients (name, color, platform, created_at) VALUES (?, ?, ?, ?)",
        (payload.name, payload.color, payload.platform, datetime.now().isoformat(timespec="seconds")),
    )
    db.commit()
    row = db.execute("SELECT * FROM clients WHERE id = ?", (cur.lastrowid,)).fetchone()
    return dict(row)


@router.patch("/{client_id}", response_model=Client)
def update_client(client_id: int, payload: ClientUpdate, db: sqlite3.Connection = Depends(get_db)):
    fields = payload.model_dump(exclude_unset=True)
    if not fields:
        raise HTTPException(400, "Нет полей для обновления")
    sets = ", ".join(f"{k} = ?" for k in fields)
    db.execute(f"UPDATE clients SET {sets} WHERE id = ?", (*fields.values(), client_id))
    db.commit()
    row = db.execute("SELECT * FROM clients WHERE id = ?", (client_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Клиент не найден")
    return dict(row)


@router.delete("/{client_id}", status_code=204)
def delete_client(client_id: int, db: sqlite3.Connection = Depends(get_db)):
    db.execute("DELETE FROM clients WHERE id = ?", (client_id,))
    db.commit()
