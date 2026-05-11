from __future__ import annotations

import re

from src.schemas.cases import EvidenceType


class EvidenceModerationService:
    profanity_patterns = [
        re.compile(pattern, flags=re.IGNORECASE)
        for pattern in [
            r"\bhp\b",
            r"\bhijueputa\b",
            r"\bmalparid[oa]\b",
            r"\bgonorrea\b",
            r"\bmaric[ao]\b",
            r"\bcare?verga\b",
            r"\bcare?chimba\b",
            r"\bhpta\b",
            r"\bputa\b",
        ]
    ]
    threat_patterns = [
        re.compile(pattern, flags=re.IGNORECASE)
        for pattern in [
            r"\bte voy a matar\b",
            r"\blo voy a matar\b",
            r"\bte voy a pegar\b",
            r"\bte voy a joder\b",
            r"\bte voy a hacer da[nñ]o\b",
            r"\bvas a ver\b",
            r"\bamenaz",
            r"\bsi no .* te (?:pego|mato|jodo)\b",
        ]
    ]
    evidentiary_types = {
        EvidenceType.CHAT_CAPTURE,
        EvidenceType.AUDIO_CASE_NARRATION,
        EvidenceType.AUDIO_WHATSAPP,
        EvidenceType.PDF_DOCUMENT,
        EvidenceType.IMAGE_DOCUMENT,
        EvidenceType.FREE_TEXT,
        EvidenceType.CIVIL_REGISTRY,
        EvidenceType.IDENTITY_DOCUMENT,
        EvidenceType.RESPONDENT_REFERENCE,
        EvidenceType.EXPENSE_SUPPORT,
        EvidenceType.INCOME_SUPPORT,
    }

    def evaluate(
        self,
        *,
        evidence_type: EvidenceType,
        description: str | None,
        extracted_text: str | None,
        transcription_text: str | None,
    ) -> dict:
        combined_text = self._normalize(
            "\n".join(
                part for part in [description or "", extracted_text or "", transcription_text or ""] if part
            )
        )
        has_profanity = any(pattern.search(combined_text) for pattern in self.profanity_patterns)
        has_threats = any(pattern.search(combined_text) for pattern in self.threat_patterns)
        is_evidence_context = evidence_type in self.evidentiary_types

        if is_evidence_context and (has_profanity or has_threats):
            return {
                "moderation_scope": "evidence",
                "should_block": False,
                "evidentiary_language_allowed": True,
                "contains_profanity": has_profanity,
                "contains_threats": has_threats,
                "rationale": "El contenido fuerte se conserva porque forma parte potencial de la evidencia del caso y no de una salida propia del sistema.",
            }

        return {
            "moderation_scope": "evidence",
            "should_block": False,
            "evidentiary_language_allowed": is_evidence_context,
            "contains_profanity": has_profanity,
            "contains_threats": has_threats,
            "rationale": "No se detecto lenguaje fuerte relevante o el contenido fue tratado como evidencia sin bloqueo automatico.",
        }

    @staticmethod
    def _normalize(value: str) -> str:
        return re.sub(r"\s+", " ", value).strip().lower()