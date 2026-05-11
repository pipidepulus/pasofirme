from __future__ import annotations

import io

from openai import OpenAI

from src.core.config import Settings


class AudioTranscriptionService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._client = OpenAI(api_key=settings.openai_api_key) if settings.openai_api_key else None

    def transcribe(self, *, file_name: str, mime_type: str | None, content: bytes) -> str:
        if not content:
            return ""
        if self._client is None:
            return "Transcripción no disponible automáticamente porque OPENAI_API_KEY no está configurada."
        response = self._client.audio.transcriptions.create(
            model=self.settings.openai_transcription_model,
            file=(file_name, io.BytesIO(content), mime_type or "application/octet-stream"),
            language="es",
        )
        return (getattr(response, "text", None) or "").strip()
