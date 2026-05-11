from __future__ import annotations

from io import BytesIO
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from src.agents.case_data_projection_agent import CaseDataProjectionAgent
from src.agents.checklist_agent import ChecklistAgent
from src.agents.dossier_agent import DossierAgent
from src.agents.evidence_intake_agent import EvidenceIntakeAgent
from src.core.config import Settings, get_settings
from src.core.database import get_db_session
from src.orchestrator.case_workflow_orchestrator import CaseWorkflowOrchestrator
from src.repositories.case_evidence_repository import CaseEvidenceRepository
from src.repositories.case_repository import CaseRepository
from src.repositories.kb_repository import KbChunkRepository
from src.repositories.kb_source_repository import KbSourceRepository
from src.schemas.cases import (
    CaseChecklistEvaluationResponse,
    CaseCreateRequest,
    CaseCreateResponse,
    CaseDossierGenerateResponse,
    CaseDetailResponse,
    CaseEvidenceCreateRequest,
    CaseListResponse,
    CaseEvidenceResponse,
    CaseIntakeUpdateRequest,
    CaseStatus,
    EvidenceType,
    WorkflowTraceResponse,
)
from src.services.audio_normalization_service import AudioNormalizationService
from src.services.audio_transcription_service import AudioTranscriptionService
from src.services.case_service import CaseService
from src.services.chat_structuring_service import ChatStructuringService
from src.services.content_extraction_service import ContentExtractionService
from src.services.dossier_generation_service import DossierGenerationService
from src.services.document_identity_extraction_service import DocumentIdentityExtractionService
from src.services.evidence_classification_service import EvidenceClassificationService
from src.services.evidence_moderation_service import EvidenceModerationService
from src.services.metadata_sanitization_service import MetadataSanitizationService
from src.services.narrative_moderation_service import NarrativeModerationService
from src.services.embedding_service import EmbeddingService
from src.services.evidence_analysis_service import EvidenceAnalysisService
from src.services.expediente_checklist_service import ExpedienteChecklistService
from src.services.kb_service import KbService
from src.services.ocr_validation_error import OcrQualityValidationError, OcrUnavailableError


router = APIRouter(tags=["cases"])


def get_case_service(session: Session = Depends(get_db_session)) -> CaseService:
    return CaseService(CaseRepository(session), NarrativeModerationService())


def get_evidence_analysis_service(settings: Settings = Depends(get_settings)) -> EvidenceAnalysisService:
    return EvidenceAnalysisService(
        ContentExtractionService(),
        AudioTranscriptionService(settings),
        AudioNormalizationService(),
        EvidenceClassificationService(),
        ChatStructuringService(),
        EvidenceModerationService(),
        DocumentIdentityExtractionService(),
    )


def get_case_evidence_repository(session: Session = Depends(get_db_session)) -> CaseEvidenceRepository:
    return CaseEvidenceRepository(session)


def _to_evidence_response(record) -> CaseEvidenceResponse:
    metadata = record["metadata"] or {}
    has_normalized_audio = bool(record["normalized_binary_content"])
    return CaseEvidenceResponse(
        evidence_id=record["id"],
        case_id=record["case_id"],
        evidence_type=record["evidence_type"],
        file_name=record["file_name"],
        mime_type=record["mime_type"],
        description=record["description"],
        normalized_file_name=record["normalized_file_name"],
        normalized_mime_type=record["normalized_mime_type"],
        has_normalized_audio=has_normalized_audio,
        classification_label=metadata.get("classification_label"),
        classification_confidence=metadata.get("classification_confidence"),
        classification_rationale=metadata.get("classification_rationale"),
        annex_title=metadata.get("annex_title"),
        original_download_path=f"/cases/{record['case_id']}/evidence/{record['id']}/download?variant=original",
        normalized_download_path=(
            f"/cases/{record['case_id']}/evidence/{record['id']}/download?variant=normalized"
            if has_normalized_audio
            else None
        ),
        structured_chat=metadata.get("structured_chat"),
        extracted_text=record["extracted_text"],
        transcription_text=record["transcription_text"],
        workflow_trace=(
            WorkflowTraceResponse.model_validate(metadata["workflow_trace"])
            if metadata.get("workflow_trace")
            else None
        ),
        created_at=record["created_at"],
    )


def get_expediente_checklist_service(session: Session = Depends(get_db_session)) -> ExpedienteChecklistService:
    case_repository = CaseRepository(session)
    kb_service = KbService(KbSourceRepository(session), KbChunkRepository(session), EmbeddingService(get_settings()))
    return ExpedienteChecklistService(case_repository, kb_service)


def get_dossier_generation_service(session: Session = Depends(get_db_session)) -> DossierGenerationService:
    case_repository = CaseRepository(session)
    case_service = CaseService(case_repository)
    kb_service = KbService(KbSourceRepository(session), KbChunkRepository(session), EmbeddingService(get_settings()))
    checklist_service = ExpedienteChecklistService(case_repository, kb_service)
    return DossierGenerationService(case_repository, case_service, checklist_service, kb_service)


def get_case_workflow_orchestrator(
    case_service: CaseService = Depends(get_case_service),
    evidence_analysis_service: EvidenceAnalysisService = Depends(get_evidence_analysis_service),
    evidence_repository: CaseEvidenceRepository = Depends(get_case_evidence_repository),
    checklist_service: ExpedienteChecklistService = Depends(get_expediente_checklist_service),
    dossier_service: DossierGenerationService = Depends(get_dossier_generation_service),
) -> CaseWorkflowOrchestrator:
    return CaseWorkflowOrchestrator(
        case_service=case_service,
        evidence_intake_agent=EvidenceIntakeAgent(
            evidence_analysis_service,
            MetadataSanitizationService(),
            evidence_repository,
        ),
        case_data_projection_agent=CaseDataProjectionAgent(case_service),
        checklist_agent=ChecklistAgent(checklist_service),
        dossier_agent=DossierAgent(dossier_service),
    )


@router.post("/cases", response_model=CaseCreateResponse, status_code=status.HTTP_201_CREATED)
def create_case(
    payload: CaseCreateRequest,
    case_service: CaseService = Depends(get_case_service),
) -> CaseCreateResponse:
    return case_service.create_case(payload)


@router.get("/cases", response_model=CaseListResponse)
def list_cases(
    query: str | None = Query(default=None, alias="q", min_length=1),
    status_filter: CaseStatus | None = Query(default=None, alias="status"),
    limit: int = Query(default=20, ge=1, le=100),
    case_service: CaseService = Depends(get_case_service),
) -> CaseListResponse:
    return case_service.list_cases(query=query, status=status_filter.value if status_filter else None, limit=limit)


@router.get("/cases/{case_id}", response_model=CaseDetailResponse)
def get_case(
    case_id: UUID,
    case_service: CaseService = Depends(get_case_service),
) -> CaseDetailResponse:
    record = case_service.get_case(case_id)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Case not found")
    return record


@router.post("/cases/{case_id}/intake", response_model=CaseDetailResponse)
def update_case_intake(
    case_id: UUID,
    payload: CaseIntakeUpdateRequest,
    case_service: CaseService = Depends(get_case_service),
) -> CaseDetailResponse:
    record = case_service.update_intake(case_id, payload)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Case not found")
    return record


@router.post("/cases/{case_id}/evidence", response_model=CaseEvidenceResponse)
async def upload_case_evidence(
    case_id: UUID,
    evidence_type: EvidenceType = Form(...),
    description: str | None = Form(default=None),
    file: UploadFile | None = File(default=None),
    workflow_orchestrator: CaseWorkflowOrchestrator = Depends(get_case_workflow_orchestrator),
) -> CaseEvidenceResponse:
    payload = CaseEvidenceCreateRequest(
        evidence_type=evidence_type,
        file_name=file.filename if file is not None else None,
        mime_type=file.content_type if file is not None else None,
        description=description,
    )
    try:
        result = await workflow_orchestrator.ingest_case_evidence(
            case_id=case_id,
            payload=payload,
            upload=file,
        )
    except OcrQualityValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    except OcrUnavailableError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    return _to_evidence_response(result.record)


@router.get("/cases/{case_id}/evidence", response_model=list[CaseEvidenceResponse])
def list_case_evidence(
    case_id: UUID,
    case_service: CaseService = Depends(get_case_service),
    evidence_repository: CaseEvidenceRepository = Depends(get_case_evidence_repository),
) -> list[CaseEvidenceResponse]:
    if case_service.get_case(case_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Case not found")
    return [_to_evidence_response(record) for record in evidence_repository.list_case_evidence(case_id)]


@router.get("/cases/{case_id}/evidence/{evidence_id}/download")
def download_case_evidence(
    case_id: UUID,
    evidence_id: UUID,
    variant: str = Query(default="original"),
    evidence_repository: CaseEvidenceRepository = Depends(get_case_evidence_repository),
) -> StreamingResponse:
    record = evidence_repository.get_evidence(case_id, evidence_id)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evidence not found")

    if variant == "normalized":
        content = record["normalized_binary_content"]
        file_name = record["normalized_file_name"] or "evidence.bin"
        mime_type = record["normalized_mime_type"] or "application/octet-stream"
        if not content:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Normalized evidence not found")
    else:
        content = record["binary_content"]
        file_name = record["file_name"] or "evidence.bin"
        mime_type = record["mime_type"] or "application/octet-stream"
        if not content:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Original evidence not found")

    return StreamingResponse(
        BytesIO(content),
        media_type=mime_type,
        headers={"Content-Disposition": f'attachment; filename="{file_name}"'},
    )


@router.post("/cases/{case_id}/checklist/evaluate", response_model=CaseChecklistEvaluationResponse)
def evaluate_case_checklist(
    case_id: UUID,
    workflow_orchestrator: CaseWorkflowOrchestrator = Depends(get_case_workflow_orchestrator),
) -> CaseChecklistEvaluationResponse:
    try:
        return workflow_orchestrator.evaluate_case_checklist(case_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/cases/{case_id}/dossier/generate", response_model=CaseDossierGenerateResponse)
def generate_case_dossier(
    case_id: UUID,
    workflow_orchestrator: CaseWorkflowOrchestrator = Depends(get_case_workflow_orchestrator),
) -> CaseDossierGenerateResponse:
    try:
        return workflow_orchestrator.generate_case_dossier(case_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/cases/{case_id}/dossier/download")
def download_case_dossier(
    case_id: UUID,
    workflow_orchestrator: CaseWorkflowOrchestrator = Depends(get_case_workflow_orchestrator),
) -> StreamingResponse:
    try:
        payload, file_name = workflow_orchestrator.build_case_dossier(case_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    return StreamingResponse(
        BytesIO(payload),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="{file_name}"'},
    )
