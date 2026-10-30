# Рабочий стол

Личный таск-менеджер с тайм-трекингом: веб-дашборд + Telegram-бот, общий бэкенд на FastAPI + SQLite.

## Структура

```
work-dashboard/
├── backend/
│   ├── main.py          # FastAPI: REST + отдача фронта
│   ├── db.py            # SQLite (clients / tasks / time_log)
│   ├── models.py        # Pydantic-схемы
│   ├── routes/          # clients.py, tasks.py, time_log.py
│   └── bot/
│       ├── bot.py       # точка входа aiogram
│       ├── handlers.py  # /today, добавление текстом/голосом, отметка
│       ├── api.py       # клиент к бэкенду (httpx)
│       ├── voice.py     # транскрипция голосовых (Groq Whisper)
│       └── scheduler.py # APScheduler: утренний дайджест + напоминания
├── frontend/            # index.html / style.css / app.js (чистый JS)
└── data/work.db         # БД (путь через DATA_DIR)
```

## Запуск

```bash
# из корня work-dashboard, venv проекта — ../.venv
cp .env.example .env          # заполнить BOT_TOKEN, GROQ_API_KEY и т.д.

# 1) Бэкенд + дашборд (одним процессом, фронт отдаётся на /)
../.venv/bin/python -m uvicorn backend.main:app --reload --port 8077
# → дашборд: http://localhost:8077

# 2) Telegram-бот (отдельным процессом, ходит в бэкенд по API_BASE)
../.venv/bin/python -m backend.bot.bot
```

`/start` в боте подскажет твой `chat_id` — впиши его в `.env` как `OWNER_CHAT_ID`,
тогда заработают утренний дайджест (`DIGEST_TIME`) и напоминания о дедлайнах.

## Что умеет

**Дашборд:** виды «Сегодня / Неделя / Клиенты», чекбоксы, таймер по задаче,
голосовой ввод (Web Speech API), часы по клиентам, добавление/удаление задач и клиентов.

**Повторяющиеся задачи:** задача с `repeat` = daily/weekdays/weekly — «шаблон».
Экземпляры на будущие дни создаются лениво при запросе дня/недели
(`backend/recurrence.py`), без фонового джоба — работает, даже если сервер был
выключен. Дубли отсекает UNIQUE-индекс `(template_id, date)`. Горизонт генерации
за один запрос ограничен `HORIZON_DAYS` (92 дня). Отметка/удаление экземпляра не
трогает шаблон; удаление шаблона просто прекращает генерацию.

**Бот:** `/today` с кнопками отметки, добавление задачи текстом или голосовым
(Groq распознаёт ru), утренний дайджест, напоминание за час до дедлайна.

## Деплой (VPS bsmhermes.ru)

- `DATA_DIR` → постоянный каталог (чтобы `work.db` переживал рестарты).
- Два процесса под systemd/supervisor: uvicorn (бэкенд+фронт) и бот.
- Секреты — в env хостинга, не в репозиторий (см. `.gitignore`).
- CORS в `main.py` сузить со `*` до домена.
