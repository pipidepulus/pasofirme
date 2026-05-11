import hashlib
import math

from openai import OpenAI

from src.core.config import Settings


class EmbeddingService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._client = OpenAI(api_key=settings.openai_api_key) if settings.openai_api_key else None

    def embed_query(self, text: str) -> list[float]:
        return self._embed_single(text)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        if self._client is None:
            return [self._fallback_embedding(text) for text in texts]
        response = self._client.embeddings.create(
            model=self.settings.openai_embedding_model,
            input=texts,
        )
        return [item.embedding for item in response.data]

    def _embed_single(self, text: str) -> list[float]:
        if self._client is None:
            return self._fallback_embedding(text)
        response = self._client.embeddings.create(
            model=self.settings.openai_embedding_model,
            input=text,
        )
        return response.data[0].embedding

    def _fallback_embedding(self, text: str) -> list[float]:
        dimensions = self.settings.kb_embedding_dimensions
        vector = [0.0] * dimensions
        normalized = " ".join(text.lower().split())
        if not normalized:
            return vector
        for token in normalized.split(" "):
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            bucket = int.from_bytes(digest[:4], byteorder="big") % dimensions
            sign = -1.0 if digest[4] % 2 else 1.0
            magnitude = 1.0 + (digest[5] / 255.0)
            vector[bucket] += sign * magnitude
        norm = math.sqrt(sum(value * value for value in vector))
        if norm == 0:
            return vector
        return [value / norm for value in vector]