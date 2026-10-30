"""Хендлеры бота: /today, добавление задач текстом и голосом, отметка выполнения."""
from __future__ import annotations

from datetime import datetime

from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from . import api
from .voice import transcribe

router = Router()


def today_str() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def _keyboard(tasks: list) -> InlineKeyboardMarkup | None:
    rows = []
    for t in tasks:
        mark = "✅" if t["status"] == "done" else "⬜"
        nxt = "todo" if t["status"] == "done" else "done"
        title = t["title"][:40]
        rows.append([InlineKeyboardButton(text=f"{mark} {title}", callback_data=f"toggle:{t['id']}:{nxt}")])
    return InlineKeyboardMarkup(inline_keyboard=rows) if rows else None


async def render_today() -> tuple[str, InlineKeyboardMarkup | None]:
    tasks = await api.get_tasks(date=today_str())
    if not tasks:
        return "На сегодня задач нет 🎉", None
    done = sum(1 for t in tasks if t["status"] == "done")
    text = f"<b>Сегодня</b> — {len(tasks) - done} в работе · {done} готово\nНажми, чтобы отметить:"
    return text, _keyboard(tasks)


@router.message(CommandStart())
async def start(m: Message) -> None:
    await m.answer(
        "Привет! Это твой рабочий стол ✦\n\n"
        f"Твой chat_id: <code>{m.chat.id}</code>\n"
        "Добавь его в <code>.env</code> как <code>OWNER_CHAT_ID</code> — буду слать утренний дайджест "
        "и напоминания о дедлайнах.\n\n"
        "<b>Что умею:</b>\n"
        "/today — задачи на сегодня (с кнопками отметки)\n"
        "Напиши текст — добавлю задачу на сегодня\n"
        "Пришли голосовое — распознаю и добавлю"
    )


@router.message(Command("today"))
async def cmd_today(m: Message) -> None:
    text, kb = await render_today()
    await m.answer(text, reply_markup=kb)


@router.callback_query(F.data.startswith("toggle:"))
async def cb_toggle(cb: CallbackQuery) -> None:
    _, tid, nxt = cb.data.split(":")
    await api.set_status(int(tid), nxt)
    text, kb = await render_today()
    if cb.message:
        await cb.message.edit_text(text, reply_markup=kb)
    await cb.answer("Готово ✅" if nxt == "done" else "Вернул в работу")


@router.message(F.voice)
async def msg_voice(m: Message, bot: Bot) -> None:
    note = await m.answer("🎙 Распознаю…")
    try:
        f = await bot.get_file(m.voice.file_id)
        buf = await bot.download_file(f.file_path)
        text = await transcribe(buf.read())
    except Exception as e:  # noqa: BLE001
        await note.edit_text(f"Не удалось распознать: {e}")
        return
    if not text:
        await note.edit_text("Пустая расшифровка 🤷")
        return
    t = await api.create_task(text, date=today_str())
    await note.edit_text(f"➕ Добавил на сегодня: <b>{t['title']}</b>")


@router.message(F.text & ~F.text.startswith("/"))
async def msg_text(m: Message) -> None:
    t = await api.create_task(m.text.strip(), date=today_str())
    await m.answer(f"➕ Добавил на сегодня: <b>{t['title']}</b>")
