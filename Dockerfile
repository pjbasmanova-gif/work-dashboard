FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend ./backend
COPY frontend ./frontend

ENV DATA_DIR=/data
EXPOSE 8077

# По умолчанию — бэкенд+фронт. Бот переопределяет command в compose.
CMD ["python", "-m", "uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8077"]
