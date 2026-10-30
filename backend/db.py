"""SQLite-подключение и схема БД.

Одна БД-файл (путь через env DATA_DIR, по умолчанию ./data/work.db).
Соединение на запрос — через FastAPI-зависимость get_db().
"""
from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Iterator

DATA_DIR = Path(os.getenv("DATA_DIR", Path(__file__).resolve().parent.parent / "data"))
DB_PATH = DATA_DIR / "work.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS clients (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT    NOT NULL,
    color      TEXT    NOT NULL DEFAULT '#6c8cff',
    platform   TEXT,
    created_at TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS tasks (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    title        TEXT    NOT NULL,
    client_id    INTEGER REFERENCES clients(id) ON DELETE SET NULL,
    date         TEXT,                       -- плановый день YYYY-MM-DD (для видов «Сегодня»/«Неделя»)
    deadline     TEXT,                       -- жёсткий дедлайн (ISO datetime) для напоминаний
    repeat       TEXT    NOT NULL DEFAULT 'none',  -- none|daily|weekdays|weekly
    status       TEXT    NOT NULL DEFAULT 'todo',  -- todo|done
    created_at   TEXT    NOT NULL,
    completed_at TEXT,
    template_id  INTEGER                      -- если задача — экземпляр повтора, тут id шаблона
);

CREATE TABLE IF NOT EXISTS time_log (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id    INTEGER REFERENCES tasks(id)   ON DELETE SET NULL,
    client_id  INTEGER REFERENCES clients(id) ON DELETE SET NULL,
    started_at TEXT    NOT NULL,
    ended_at   TEXT,
    note       TEXT
);

CREATE INDEX IF NOT EXISTS idx_tasks_date   ON tasks(date);
CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);
CREATE INDEX IF NOT EXISTS idx_timelog_client ON time_log(client_id);
-- один экземпляр повтора на (шаблон, день): защита от дублей при генерации
CREATE UNIQUE INDEX IF NOT EXISTS idx_tasks_recur ON tasks(template_id, date) WHERE template_id IS NOT NULL;
"""


def connect() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    # check_same_thread=False: FastAPI гоняет sync-эндпоинты в threadpool,
    # соединение создаётся и используется в разных потоках. Каждый запрос
    # держит своё соединение и закрывает его → гонок нет.
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    conn = connect()
    try:
        # миграция старых БД: добавить template_id, если его ещё нет
        cols = [r[1] for r in conn.execute("PRAGMA table_info(tasks)").fetchall()]
        if cols and "template_id" not in cols:
            conn.execute("ALTER TABLE tasks ADD COLUMN template_id INTEGER")
        conn.executescript(SCHEMA)
        conn.commit()
    finally:
        conn.close()


def get_db() -> Iterator[sqlite3.Connection]:
    """FastAPI-зависимость: соединение на время запроса."""
    conn = connect()
    try:
        yield conn
    finally:
        conn.close()
