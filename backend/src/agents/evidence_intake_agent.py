from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from fastapi import UploadFile
from sqlalchemy.engine import RowMapping

from src.agents.base import AgentBase
from src.repositories.case_evidence_repository import CaseEvidenceRepository
from src.schemas.cases import CaseEvidenceCreateRequest, WorkflowTraceResponse
from src.services.evidence_analysis_service import EvidenceAnalysisService
from src.services.metadata_sanitization_service import MetadataSanitizationService


@dataclass(frozen=True)
class EvidenceIntakeResult:
    record: RowMapping
    derived_case_data: dict[str, dict]


class EvidenceIntakeAgent(AgentBase):
    name = "evidence_intake_agent"

    def __init__(
        self,
        evidence_analysis_service: EvidenceAnalysisService,
        metadata_sanitization_service: MetadataSanitizationService,
        evidence_repository: CaseEvidenceRepository,
    ) -> None:
        self.evidence_analysis_service = evidence_analysis_service
        self.metadata_sanitization_service = metadata_sanitization_service
        self.evidence_repository = evidence_repository

    async def run(
        self,
        *,
        case_id: UUID,
        payload: CaseEvidenceCreateRequest,
        upload: UploadFile | None,
    ) -> EvidenceIntakeResult:
        processed = await self.evidence_analysis_service.analyze_upload(payload, upload)
        evidence_metadata = self.metadata_sanitization_service.sanitize(
            {
                "uploaded_via": "api",
                "storage_mode": "original_binary",
                "original_file_name": payload.file_name,
                "original_mime_type": payload.mime_type,
                "normalized_file_name": processed["normalized_file_name"],
                "normalized_mime_type": processed["normalized_mime_type"],
                "normalized_audio_available": bool(processed["normalized_binary_content"]),
                "transcription_available": bool(processed["transcription_text"]),
                "classification_label": processed["classification_label"],
                "classification_confidence": processed["classification_confidence"],
                "classification_rationale": processed["classification_rationale"],
                "annex_title": processed["annex_title"],
                "structured_chat": processed["structured_chat"],
                "moderation_scope": (processed["moderation"] or {}).get("moderation_scope"),
                "should_block_as_generated_content": (processed["moderation"] or {}).get("should_block"),
                "evidentiary_language_allowed": (processed["moderation"] or {}).get("evidentiary_language_allowed"),
                "contains_profanity": (processed["moderation"] or {}).get("contains_profanity"),
                "contains_threats": (processed["moderation"] or {}).get("contains_threats"),
                "moderation_rationale": (processed["moderation"] or {}).get("rationale"),
                "derived_case_data": processed["derived_case_data"],
            }
        )
        record = self.evidence_repository.create_evidence(
            case_id=case_id,
            evidence_type=payload.evidence_type.value,
            file_name=payload.file_name,
            mime_type=payload.mime_type,
            description=payload.description,
            binary_content=processed["binary_content"],
            normalized_file_name=processed["normalized_file_name"],
            normalized_mime_type=processed["normalized_mime_type"],
            normalized_binary_content=processed["normalized_binary_content"],
            extracted_text=processed["extracted_text"],
            transcription_text=processed["transcription_text"],
            metadata=evidence_metadata,
        )
        return EvidenceIntakeResult(
            record=record,
            derived_case_data=processed["derived_case_data"] or {},
        )

    def attach_workflow_trace(
        self,
        *,
        case_id: UUID,
        evidence_id: UUID,
        workflow_trace: WorkflowTraceResponse,
    ) -> RowMapping | None:
        metadata_patch = self.metadata_sanitization_service.sanitize(
            {"workflow_trace": workflow_trace.model_dump(mode="json")}
        )
        return self.evidence_repository.update_metadata(case_id, evidence_id, metadata_patch)