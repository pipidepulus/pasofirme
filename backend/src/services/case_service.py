from __future__ import annotations

from uuid import UUID

from src.repositories.case_repository import CaseRepository
from src.schemas.cases import (
    CasePartyIdentity,
    CaseCreateRequest,
    CaseCreateResponse,
    CaseDetailResponse,
    CaseIntakeUpdateRequest,
    CaseListItemResponse,
    CaseListResponse,
    ClaimantRole,
    WorkflowTraceResponse,
)
from src.services.narrative_moderation_service import NarrativeModerationService


class CaseService:
    def __init__(self, case_repository: CaseRepository, narrative_moderation_service: NarrativeModerationService | None = None) -> None:
        self.case_repository = case_repository
        self.narrative_moderation_service = narrative_moderation_service or NarrativeModerationService()

    def create_case(self, payload: CaseCreateRequest) -> CaseCreateResponse:
        self.narrative_moderation_service.evaluate(payload.narrative_text)
        record = self.case_repository.create_case(payload)
        return CaseCreateResponse(
            case_id=record["id"],
            control_number=self._format_control_number(record["control_number"]),
            status=record["status"],
            next_step="upload_initial_evidence",
        )

    def get_case(self, case_id: UUID) -> CaseDetailResponse | None:
        record = self.case_repository.get_case(case_id)
        if record is None:
            return None
        return self._to_detail(record)

    def update_intake(self, case_id: UUID, payload: CaseIntakeUpdateRequest) -> CaseDetailResponse | None:
        if payload.narrative_text is not None:
            self.narrative_moderation_service.evaluate(payload.narrative_text)
        record = self.case_repository.update_intake(case_id, payload)
        if record is None:
            return None
        return self._to_detail(record)

    def update_metadata(self, case_id: UUID, metadata_patch: dict) -> CaseDetailResponse | None:
        record = self.case_repository.update_metadata(case_id, metadata_patch)
        if record is None:
            return None
        return self._to_detail(record)

    def list_cases(self, *, query: str | None = None, status: str | None = None, limit: int = 20) -> CaseListResponse:
        records, total = self.case_repository.list_cases(query=query, status=status, limit=limit)
        return CaseListResponse(
            items=[self._to_list_item(record) for record in records],
            total=total,
        )

    @staticmethod
    def _format_control_number(value: int) -> str:
        return f"PF-{value:06d}"

    def _to_detail(self, record) -> CaseDetailResponse:
        metadata = record.get("metadata") or {}
        return CaseDetailResponse(
            case_id=record["id"],
            control_number=self._format_control_number(record["control_number"]),
            claimant_role=self._normalize_claimant_role(record["claimant_role"]),
            goal=record["goal"],
            status=record["status"],
            narrative_text=record["narrative_text"],
            child_data=self._normalize_party_data(record.get("child_data") or metadata.get("child_data")),
            caregiver_data=self._normalize_party_data(record.get("caregiver_data") or metadata.get("caregiver_data")),
            respondent_data=self._normalize_party_data(record.get("respondent_data") or metadata.get("respondent_data")),
            child_summary=record["child_summary"],
            caregiver_summary=record["caregiver_summary"],
            respondent_summary=record["respondent_summary"],
            claim_summary=record["claim_summary"],
            evidence_count=int(record["evidence_count"]),
            last_checklist_trace=self._normalize_workflow_trace(metadata.get("last_checklist_trace")),
            last_dossier_trace=self._normalize_workflow_trace(metadata.get("last_dossier_trace")),
            created_at=record["created_at"],
            updated_at=record["updated_at"],
        )

    def _to_list_item(self, record) -> CaseListItemResponse:
        narrative_text = (record["narrative_text"] or "").strip()
        preview = narrative_text[:180].strip()
        if narrative_text and len(narrative_text) > 180:
            preview = f"{preview}..."
        if not preview:
            preview = "Caso abierto sin relato visible todavía."

        return CaseListItemResponse(
            case_id=record["id"],
            control_number=self._format_control_number(record["control_number"]),
            claimant_role=self._normalize_claimant_role(record["claimant_role"]),
            goal=record["goal"],
            status=record["status"],
            narrative_preview=preview,
            evidence_count=int(record["evidence_count"]),
            created_at=record["created_at"],
            updated_at=record["updated_at"],
        )

    @staticmethod
    def _normalize_claimant_role(value: str) -> ClaimantRole:
        if value == "defensor":
            return ClaimantRole.FAMILIAR_CUIDADOR
        return ClaimantRole(value)

    @staticmethod
    def _normalize_party_data(value: dict | None) -> CasePartyIdentity | None:
        if not value:
            return None
        return CasePartyIdentity.model_validate(value)

    @staticmethod
    def _normalize_workflow_trace(value: dict | None) -> WorkflowTraceResponse | None:
        if not value:
            return None
        return WorkflowTraceResponse.model_validate(value)
