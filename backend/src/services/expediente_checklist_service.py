from __future__ import annotations

import re
import unicodedata
from typing import Any
from uuid import UUID

from src.repositories.case_repository import CaseRepository
from src.schemas.cases import CaseChecklistEvaluationResponse, CaseStatus, EvidenceType
from src.services.kb_service import KbService


class ExpedienteChecklistService:
    def __init__(self, case_repository: CaseRepository, kb_service: KbService) -> None:
        self.case_repository = case_repository
        self.kb_service = kb_service

    def evaluate(self, case_id: UUID) -> CaseChecklistEvaluationResponse:
        case_record = self.case_repository.get_case(case_id)
        if case_record is None:
            raise ValueError("Case not found")

        evidence = self.case_repository.list_case_evidence(case_id)
        evidence_types = {item["evidence_type"] for item in evidence}
        metadata = case_record.get("metadata") or {}
        child_data = self._party_payload(case_record.get("child_data") or metadata.get("child_data"))
        caregiver_data = self._party_payload(case_record.get("caregiver_data") or metadata.get("caregiver_data"))
        respondent_data = self._party_payload(case_record.get("respondent_data") or metadata.get("respondent_data"))
        extracted_fragments = [
            item["transcription_text"] or item["extracted_text"]
            for item in evidence
            if (item["transcription_text"] or item["extracted_text"])
        ]

        missing_critical: list[str] = []
        missing_recommended: list[str] = []
        warnings: list[str] = []

        if EvidenceType.CIVIL_REGISTRY.value not in evidence_types:
            missing_critical.append("registro civil del menor")
        if EvidenceType.IDENTITY_DOCUMENT.value not in evidence_types:
            missing_critical.append("documento de identidad de quien solicita")
        if not self._has_minimum_identity(child_data):
            missing_critical.append("identificacion minima del menor")
        if not self._has_minimum_identity(caregiver_data):
            missing_critical.append("identificacion de la persona solicitante")
        if not self._has_basic_name(respondent_data) and not (case_record.get("respondent_summary") or "").strip():
            missing_critical.append("identificacion basica de la parte obligada")
        if not case_record["narrative_text"].strip():
            missing_critical.append("relato basico del caso")

        if EvidenceType.EXPENSE_SUPPORT.value not in evidence_types:
            missing_recommended.append("soportes de gastos del menor")
        if EvidenceType.INCOME_SUPPORT.value not in evidence_types:
            missing_recommended.append("soportes sobre ingresos o capacidad economica del obligado")
        if EvidenceType.RESPONDENT_REFERENCE.value not in evidence_types and not str(respondent_data.get("document_number") or "").strip():
            missing_recommended.append("algún soporte para individualizar o ubicar a la parte obligada")
        if not (case_record.get("claim_summary") or "").strip():
            missing_recommended.append("pretensiones resumidas y cuantias basicas")
        if not any(evidence_type in evidence_types for evidence_type in [EvidenceType.AUDIO_CASE_NARRATION.value, EvidenceType.AUDIO_WHATSAPP.value, EvidenceType.CHAT_CAPTURE.value]):
            missing_recommended.append("alguna evidencia conversacional o narrativa adicional")

        if len(extracted_fragments) == 0:
            warnings.append("Aun no hay evidencia procesada con texto o transcripcion para enriquecer el expediente.")

        warnings.extend(
            self._build_name_consistency_warnings(
                narrative_text=case_record["narrative_text"],
                extracted_fragments=extracted_fragments,
                child_data=child_data,
                caregiver_data=caregiver_data,
                respondent_data=respondent_data,
            )
        )

        ready_for_draft = len(missing_critical) == 0
        self.case_repository.update_status(
            case_id,
            CaseStatus.READY_FOR_REVIEW if ready_for_draft else CaseStatus.NEEDS_EVIDENCE,
        )

        next_step = "generate_draft" if ready_for_draft else "upload_missing_evidence"
        return CaseChecklistEvaluationResponse(
            ready_for_draft=ready_for_draft,
            missing_critical=missing_critical,
            missing_recommended=missing_recommended,
            warnings=warnings,
            next_step=next_step,
        )

    @staticmethod
    def _party_payload(value: Any) -> dict[str, Any]:
        if isinstance(value, dict):
            return value
        return {}

    @staticmethod
    def _has_basic_name(value: dict[str, Any]) -> bool:
        return bool(str(value.get("full_name") or "").strip())

    @staticmethod
    def _has_minimum_identity(value: dict[str, Any]) -> bool:
        return bool(str(value.get("full_name") or "").strip()) and bool(str(value.get("document_number") or "").strip())

    def _build_name_consistency_warnings(
        self,
        *,
        narrative_text: str,
        extracted_fragments: list[str],
        child_data: dict[str, Any],
        caregiver_data: dict[str, Any],
        respondent_data: dict[str, Any],
    ) -> list[str]:
        declared_names = [
            str(child_data.get("full_name") or "").strip(),
            str(caregiver_data.get("full_name") or "").strip(),
            str(respondent_data.get("full_name") or "").strip(),
        ]
        declared_names = [name for name in declared_names if name]
        if not declared_names:
            return []

        full_text = "\n".join([narrative_text, *extracted_fragments])
        if not full_text.strip():
            return []

        normalized_declared = {self._normalize_name(name): name for name in declared_names}
        mentioned_names = self._extract_possible_names(full_text)
        unknown_names = [
            original
            for normalized, original in mentioned_names.items()
            if normalized and not any(self._names_look_consistent(normalized, declared) for declared in normalized_declared)
        ]

        warnings: list[str] = []
        if unknown_names:
            warnings.append(
                "Aparecen nombres en relato o anexos que no coinciden claramente con las partes declaradas: "
                f"{', '.join(sorted(unknown_names)[:5])}."
            )

        unmentioned_declared = [
            original
            for normalized, original in normalized_declared.items()
            if normalized and normalized not in self._normalize_name(full_text)
        ]
        if unmentioned_declared:
            warnings.append(
                "Los nombres declarados de las partes aun no aparecen de forma clara en relato o evidencia procesada: "
                f"{', '.join(unmentioned_declared[:3])}."
            )

        return warnings

    @staticmethod
    def _extract_possible_names(text: str) -> dict[str, str]:
        pattern = re.compile(r"\b([A-ZÁÉÍÓÚÑ][a-záéíóúñ]+(?:\s+[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+){1,3})\b")
        blocked = {
            "Codigo Civil Colombiano",
            "Codigo De Infancia",
            "Corte Constitucional",
            "Constitucion Politica",
        }
        extracted: dict[str, str] = {}
        for match in pattern.findall(text):
            normalized_original = unicodedata.normalize("NFKD", match).encode("ascii", "ignore").decode("ascii")
            if normalized_original in blocked:
                continue
            normalized = ExpedienteChecklistService._normalize_name(match)
            if normalized and normalized not in extracted:
                extracted[normalized] = match
        return extracted

    @staticmethod
    def _names_look_consistent(left: str, right: str) -> bool:
        return left == right or left in right or right in left

    @staticmethod
    def _normalize_name(value: str) -> str:
        normalized = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
        normalized = re.sub(r"[^a-zA-Z0-9\s]", " ", normalized).lower()
        normalized = re.sub(r"\s+", " ", normalized).strip()
        return normalized
