from __future__ import annotations

import re
import unicodedata

from src.schemas.cases import CasePartyIdentity, EvidenceType, PartyDocumentType


class DocumentIdentityExtractionService:
    _NAME_NOISE_TOKENS = {
        "republica",
        "colombia",
        "registraduria",
        "nacional",
        "identificacion",
        "identidad",
        "ciudadania",
        "registro",
        "civil",
        "numero",
        "documento",
        "nacimiento",
        "sexo",
        "fecha",
        "lugar",
        "firma",
        "serial",
        "nuip",
        "firma",
    }

    def extract(self, *, evidence_type: EvidenceType, extracted_text: str | None) -> dict[str, dict]:
        if not extracted_text or not extracted_text.strip():
            return {}

        if evidence_type == EvidenceType.CIVIL_REGISTRY:
            identity = self._extract_civil_registry(extracted_text)
            if identity is None:
                return {}
            return {"child_data": identity.model_dump(mode="json")}

        if evidence_type == EvidenceType.IDENTITY_DOCUMENT:
            identity = self._extract_claimant_identity(extracted_text)
            if identity is None:
                return {}
            return {"caregiver_data": identity.model_dump(mode="json")}

        return {}

    def _extract_civil_registry(self, extracted_text: str) -> CasePartyIdentity | None:
        lines = self._clean_lines(extracted_text)
        given_names = self._extract_labeled_name(lines, ["nombres", "nombre"])
        surnames = self._extract_labeled_name(lines, ["apellidos", "apellido"])
        full_name = self._join_name(given_names, surnames) or self._extract_name_candidate(lines)
        document_number = self._extract_document_number(extracted_text)

        if not full_name and not document_number:
            return None

        return CasePartyIdentity(
            full_name=full_name,
            document_type=PartyDocumentType.REGISTRO_CIVIL,
            document_number=document_number,
        )

    def _extract_claimant_identity(self, extracted_text: str) -> CasePartyIdentity | None:
        lines = self._clean_lines(extracted_text)
        given_names = self._extract_labeled_name(lines, ["nombres", "nombre"])
        surnames = self._extract_labeled_name(lines, ["apellidos", "apellido"])
        full_name = (
            self._extract_labeled_name(lines, ["apellidos y nombres", "nombres y apellidos", "nombre completo"])
            or self._join_name(given_names, surnames)
            or self._extract_name_candidate(lines)
        )
        document_type = self._detect_document_type(extracted_text)
        document_number = self._extract_document_number(extracted_text)

        if not full_name and not document_number:
            return None

        return CasePartyIdentity(
            full_name=full_name,
            document_type=document_type,
            document_number=document_number,
        )

    def _extract_labeled_name(self, lines: list[str], labels: list[str]) -> str | None:
        for index, line in enumerate(lines):
            folded = self._fold(line)
            for label in labels:
                if label not in folded:
                    continue
                remainder = self._extract_inline_value(line, label)
                if self._looks_like_name(remainder):
                    return self._normalize_person_name(remainder)
                if index + 1 < len(lines) and self._looks_like_name(lines[index + 1]):
                    return self._normalize_person_name(lines[index + 1])
        return None

    def _extract_name_candidate(self, lines: list[str]) -> str | None:
        for line in lines:
            if self._looks_like_name(line):
                return self._normalize_person_name(line)
        return None

    def _detect_document_type(self, extracted_text: str) -> PartyDocumentType:
        folded = self._fold(extracted_text)
        if "tarjeta de identidad" in folded:
            return PartyDocumentType.TARJETA_IDENTIDAD
        if "cedula de extranjeria" in folded:
            return PartyDocumentType.CEDULA_EXTRANJERIA
        if "cedula de ciudadania" in folded:
            return PartyDocumentType.CEDULA_CIUDADANIA
        if "pasaporte" in folded:
            return PartyDocumentType.PASAPORTE
        return PartyDocumentType.OTRO

    def _extract_document_number(self, extracted_text: str) -> str | None:
        patterns = [
            r"\bnuip\b\s*[:#-]?\s*([a-z0-9.-]{5,})",
            r"\bserial\b\s*[:#-]?\s*([a-z0-9.-]{5,})",
            r"\bidentifica(?:cion|cion)\b\s*[:#-]?\s*([0-9.]{5,})",
            r"\bnumero\b\s*[:#-]?\s*([0-9.]{5,})",
            r"\bn[.oº°]*\s*[:#-]?\s*([0-9.]{5,})",
        ]
        folded = self._fold(extracted_text)
        for pattern in patterns:
            match = re.search(pattern, folded, flags=re.IGNORECASE)
            if match:
                value = self._normalize_document_number(match.group(1))
                if value:
                    return value

        candidates = re.findall(r"\b\d{6,12}\b", folded)
        if candidates:
            return max(candidates, key=len)
        return None

    def _clean_lines(self, extracted_text: str) -> list[str]:
        lines: list[str] = []
        for raw_line in extracted_text.splitlines():
            cleaned = re.sub(r"\s+", " ", raw_line).strip(" :-")
            if not cleaned:
                continue
            lines.append(cleaned)
        return lines

    def _extract_inline_value(self, line: str, label: str) -> str:
        folded = self._fold(line)
        index = folded.find(label)
        if index < 0:
            return ""
        raw_value = line[index + len(label) :].strip(" :-")
        return raw_value

    def _looks_like_name(self, value: str | None) -> bool:
        if not value:
            return False
        cleaned = re.sub(r"[^A-Za-zÁÉÍÓÚÑáéíóúñ ]", " ", value)
        tokens = [token for token in cleaned.split() if len(token) > 1]
        if len(tokens) < 2 or len(tokens) > 6:
            return False
        lowered = {self._fold(token) for token in tokens}
        if lowered & self._NAME_NOISE_TOKENS:
            return False
        return True

    def _join_name(self, given_names: str | None, surnames: str | None) -> str | None:
        parts = [part for part in [given_names, surnames] if part]
        if not parts:
            return None
        return self._normalize_person_name(" ".join(parts))

    def _normalize_person_name(self, value: str) -> str:
        cleaned = re.sub(r"[^A-Za-zÁÉÍÓÚÑáéíóúñ ]", " ", value)
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        return cleaned.title() if cleaned else cleaned

    @staticmethod
    def _normalize_document_number(value: str) -> str | None:
        cleaned = re.sub(r"\s+", "", value).upper()
        cleaned = cleaned.strip(".:-")
        return cleaned or None

    @staticmethod
    def _fold(value: str) -> str:
        normalized = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
        return re.sub(r"\s+", " ", normalized).strip().lower()