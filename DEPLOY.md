# Деплой work-dashboard на VPS (Docker + существующий nginx)

На bsmhermes.ru уже работает **nginx на 80/443** (Ozon-дашборд `unit.bsmhermes.ru`).
Поэтому НЕ поднимаем второй прокси — добавляем поддомен в тот же nginx, а само
приложение крутим в Docker, слушающим только локально (`127.0.0.1:8077`).

```
Браузер ──HTTPS+пароль──▶ nginx ──▶ backend (FastAPI :8077) ──▶ том /data
                                       ▲
                                       └── bot (aiogram) ──по сети compose──┘
```

## 0. DNS
A-запись `work.bsmhermes.ru` → IP сервера (тот же, что у `unit.bsmhermes.ru`).

## 1. Код на сервер
```bash
rsync -av --exclude .venv --exclude data --exclude .env --exclude __pycache__ \
  "~/projects/work-dashboard/" user@SERVER:/opt/work-dashboard/
```

## 2. Секреты — `.env`
```bash
cd /opt/work-dashboard
cp .env.example .env
# вписать: BOT_TOKEN, GROQ_API_KEY, TZ (OWNER_CHAT_ID — после шага 5)
```
`API_BASE` и `DATA_DIR` в контейнерах проставляет compose — в `.env` их можно не трогать.

## 3. Запуск контейнеров
```bash
docker compose up -d --build
docker compose ps          # backend healthy, bot up
curl -s 127.0.0.1:8077/api/health   # {"status":"ok"}
```

## 4. nginx + TLS + пароль
```bash
sudo cp deploy/work.bsmhermes.ru.conf /etc/nginx/sites-available/
sudo ln -s /etc/nginx/sites-available/work.bsmhermes.ru.conf /etc/nginx/sites-enabled/
# пароль на вход (как у unit):
sudo htpasswd -c /etc/nginx/.htpasswd-work <логин>
# TLS:
sudo certbot --nginx -d work.bsmhermes.ru
sudo nginx -t && sudo systemctl reload nginx
```
Открыть `https://work.bsmhermes.ru` — спросит логин/пароль.

## 5. Привязать бота
В Telegram напиши боту `/start` — он пришлёт твой `chat_id`. Впиши его в `.env`
как `OWNER_CHAT_ID` и перезапусти бота, чтобы включить дайджест и напоминания:
```bash
docker compose up -d bot      # перечитает .env
```

## Обновление
```bash
cd /opt/work-dashboard && git pull   # или повторный rsync
docker compose up -d --build
```

## Заметки
- Данные (`work.db`) — на томе `wd_data`, переживают передеплой. Бэкап: `docker run --rm -v work-dashboard_wd_data:/d -v $PWD:/b alpine tar czf /b/wd_data.tgz -C /d .`
- CORS сейчас `*` (за паролем не критично); при желании сузить в `backend/main.py` до домена.
- Бот и бэкенд используют одну БД через API — отдельный том боту не нужен.
