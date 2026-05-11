from __future__ import annotations


class MetadataSanitizationService:
    forbidden_keys = {
        "narrative_text",
        "raw_text",
        "extracted_text",
        "transcription_text",
        "binary_content",
        "normalized_binary_content",
        "document_text",
        "ocr_text",
        "full_transcript",
    }

    def sanitize(self, metadata: dict | None) -> dict:
        if metadata is None:
            return {}

        sanitized: dict = {}
        for key, value in metadata.items():
            if key in self.forbidden_keys:
                continue
            if isinstance(value, str) and self._looks_like_large_duplicate_text(value):
                continue
            sanitized[key] = value
        return sanitized

    @staticmethod
    def _looks_like_large_duplicate_text(value: str) -> bool:
        normalized = value.strip()
        if len(normalized) < 280:
            return False
        spaces = normalized.count(" ")
        return spaces > 30