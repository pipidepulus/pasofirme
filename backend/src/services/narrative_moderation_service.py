from __future__ import annotations

import re


class NarrativeModerationService:
    profanity_patterns = [
        re.compile(pattern, flags=re.IGNORECASE)
        for pattern in [
            r"\bhp\b",
            r"\bhijueputa\b",
            r"\bmalparid[oa]\b",
            r"\bgonorrea\b",
            r"\bmaric[ao]\b",
            r"\bhpta\b",
            r"\bputa\b",
        ]
    ]
    threat_patterns = [
        re.compile(pattern, flags=re.IGNORECASE)
        for pattern in [
            r"\bte voy a matar\b",
            r"\bte voy a pegar\b",
            r"\bme va a pegar\b",
            r"\bme va a matar\b",
            r"\bte voy a hacer da[nñ]o\b",
            r"\bamenaz",
        ]
    ]

    def evaluate(self, narrative_text: str | None) -> dict:
        normalized = self._normalize(narrative_text or "")
        has_profanity = any(pattern.search(normalized) for pattern in self.profanity_patterns)
        has_threats = any(pattern.search(normalized) for pattern in self.threat_patterns)
        return {
            "moderation_scope": "user_narrative",
            "should_block": False,
            "evidentiary_language_allowed": True,
            "contains_profanity": has_profanity,
            "contains_threats": has_threats,
            "rationale": "El relato del caso aportado por la persona usuaria no se bloquea automaticamente por lenguaje fuerte si describe hechos del expediente.",
        }

    @staticmethod
    def _normalize(value: str) -> str:
        return re.sub(r"\s+", " ", value).strip().lower()