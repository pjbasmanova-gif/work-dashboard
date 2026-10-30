"""APScheduler: утренний дайджест + напоминания о дедлайнах."""
from __future__ import annotations

import logging
import os
from datetime import datetime

from aiogram import Bot
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from . import api
from .handlers import render_today, today_str

log = logging.getLogger("bot.scheduler")
_reminded: set[int] = set()  # чтобы не дёргать одним дедлайном дважды


async def send_digest(bot: Bot, owner: int) -> None:
    text, kb = await render_today()
    await bot.send_message(owner, "☀️ Доброе утро!\n\n" + text, reply_markup=kb)


async def check_deadlines(bot: Bot, owner: int) -> None:
    """Каждые 15 мин: если до дедлайна ≤ часа и задача не закрыта — напомнить разок."""
    try:
        tasks = await api.get_tasks(date=today_str(), status="todo")
    except Exception as e:  # noqa: BLE001
        log.warning("deadline check failed: %s", e)
        return
    now = datetime.now()
    for t in tasks:
        if not t.get("deadline"):
            continue
        try:
            dl = datetime.fromisoformat(t["deadline"])
        except ValueError:
            continue
        secs = (dl - now).total_seconds()
        if 0 <= secs <= 3600 and t["id"] not in _reminded:
            _reminded.add(t["id"])
            await bot.send_message(
                owner, f"⏰ Через час дедлайн: <b>{t['title']}</b> ({dl.strftime('%H:%M')})"
            )


def setup_scheduler(bot: Bot) -> AsyncIOScheduler | None:
    owner = os.getenv("OWNER_CHAT_ID")
    if not owner:
        log.warning("OWNER_CHAT_ID не задан — дайджест и напоминания отключены")
        return None
    owner_id = int(owner)
    digest_time = os.getenv("DIGEST_TIME", "09:00")
    hh, mm = (int(x) for x in digest_time.split(":"))

    sched = AsyncIOScheduler(timezone=os.getenv("TZ", "Europe/Moscow"))
    sched.add_job(send_digest, CronTrigger(hour=hh, minute=mm), args=[bot, owner_id], id="digest")
    sched.add_job(check_deadlines, "interval", minutes=15, args=[bot, owner_id], id="deadlines")
    sched.start()
    log.info("scheduler started: digest %s, deadline checks every 15m", digest_time)
    return sched
