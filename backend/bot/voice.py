"""Транскрипция голосовых через Groq Whisper (OpenAI-совместимый эндпоинт)."""
from __future__ import annotations

import os

import httpx

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_WHISPER_MODEL", "whisper-large-v3")
_URL = "https://api.groq.com/openai/v1/audio/transcriptions"


async def transcribe(audio: bytes, filename: str = "voice.ogg") -> str:
    """Распознаёт речь в текст. Telegram voice — ogg/opus, Groq его принимает."""
    if not GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY не задан в .env")
    async with httpx.AsyncClient(timeout=60.0) as c:
        r = await c.post(
            _URL,
            headers={"Authorization": f"Bearer {GROQ_API_KEY}"},
            files={"file": (filename, audio, "audio/ogg")},
            data={"model": GROQ_MODEL, "language": "ru"},
        )
        r.raise_for_status()
        return (r.json().get("text") or "").strip()
