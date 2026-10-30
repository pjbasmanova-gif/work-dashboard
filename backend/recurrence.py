"""Ленивая генерация повторяющихся задач.

Задача с repeat≠none и template_id IS NULL — «шаблон» (и первое вхождение на свою
дату). При запросе дня/диапазона до-создаём экземпляры на подходящие дни вперёд
от даты шаблона. Дубли отсекает UNIQUE-индекс (template_id, date) + INSERT OR IGNORE.
"""
from __future__ import annotations

import sqlite3
from datetime import date, datetime, timedelta

# Предохранитель: за один запрос материализуем не дальше этого горизонта.
# UI запрашивает максимум неделю, так что для нормальной работы незаметно,
# но защищает от «взрыва» таблицы при случайном широком диапазоне.
HORIZON_DAYS = 92


def _matches(repeat: str, anchor: date, d: date) -> bool:
    if d < anchor:
        return False
    if repeat == "daily":
        return True
    if repeat == "weekdays":
        return d.weekday() < 5            # Пн–Пт
    if repeat == "weekly":
        return d.weekday() == anchor.weekday()
    return False


def _instance_deadline(tpl_deadline: str | None, day: str) -> str | None:
    """Перенести время дедлайна шаблона на дату экземпляра."""
    if not tpl_deadline or "T" not in tpl_deadline:
        return None
    return f"{day}T{tpl_deadline.split('T', 1)[1]}"


def ensure_recurring(db: sqlite3.Connection, date_from: str, date_to: str) -> None:
    """Гарантирует наличие экземпляров повторов в диапазоне [date_from, date_to]."""
    templates = db.execute(
        "SELECT * FROM tasks WHERE repeat != 'none' AND template_id IS NULL AND date IS NOT NULL"
    ).fetchall()
    if not templates:
        return

    d0 = date.fromisoformat(date_from)
    d1 = date.fromisoformat(date_to)
    if d1 < d0:
        return
    d1 = min(d1, d0 + timedelta(days=HORIZON_DAYS))  # предохранитель
    now = datetime.now().isoformat(timespec="seconds")

    created = False
    for t in templates:
        anchor = date.fromisoformat(t["date"])
        cur = max(d0, anchor)
        while cur <= d1:
            ds = cur.isoformat()
            # на дате шаблона уже есть он сам — экземпляр не нужен
            if ds != t["date"] and _matches(t["repeat"], anchor, cur):
                db.execute(
                    """INSERT OR IGNORE INTO tasks
                       (title, client_id, date, deadline, repeat, status, created_at, template_id)
                       VALUES (?, ?, ?, ?, ?, 'todo', ?, ?)""",
                    (
                        t["title"], t["client_id"], ds,
                        _instance_deadline(t["deadline"], ds),
                        t["repeat"], now, t["id"],
                    ),
                )
                created = True
            cur += timedelta(days=1)
    if created:
        db.commit()
