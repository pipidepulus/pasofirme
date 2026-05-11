from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ClaimantRole(StrEnum):
    MADRE_CUIDADORA = "madre_cuidadora"
    PADRE_CUIDADOR = "padre_cuidador"
    FAMILIAR_CUIDADOR = "familiar_cuidador"


class CaseGoal(StrEnum):
    JUDICIAL_DEMAND = "judicial_demand"
    DRAFT_REVIEW = "draft_review"
    PROVISIONAL_MEASURE = "provisional_measure"


class PartyDocumentType(StrEnum):
    REGISTRO_CIVIL = "registro_civil"
    TARJETA_IDENTIDAD = "tarjeta_identidad"
    CEDULA_CIUDADANIA = "cedula_ciudadania"
    CEDULA_EXTRANJERIA = "cedula_extranjeria"
    PASAPORTE = "pasaporte"
    OTRO = "otro"


class CaseStatus(StrEnum):
    DRAFT = "draft"
    NEEDS_EVIDENCE = "needs_evidence"
    READY_FOR_REVIEW = "ready_for_review"
    READY_FOR_FILING = "ready_for_filing"
    FILED = "filed"
    CLOSED = "closed"


class EvidenceType(StrEnum):
    CIVIL_REGISTRY = "civil_registry"
    IDENTITY_DOCUMENT = "identity_document"
    RESPONDENT_REFERENCE = "respondent_reference"
    EXPENSE_SUPPORT = "expense_support"
    INCOME_SUPPORT = "income_support"
    PDF_DOCUMENT = "pdf_document"
    IMAGE_DOCUMENT = "image_document"
    AUDIO_WHATSAPP = "audio_whatsapp"
    AUDIO_CASE_NARRATION = "audio_case_narration"
    CHAT_CAPTURE = "chat_capture"
    FREE_TEXT = "free_text"


class CasePartyIdentity(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: str | None = None
    document_type: PartyDocumentType | None = None
    document_number: str | None = None
    relationship_to_child: str | None = None
    contact_phone: str | None = None
    contact_email: str | None = None
    address: str | None = None
    notes: str | None = None


class CaseCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    claimant_role: ClaimantRole
    narrative_text: str = Field(min_length=1)
    goal: CaseGoal


class CaseCreateResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: UUID
    control_number: str
    status: CaseStatus
    next_step: str


class CaseIntakeUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    narrative_text: str | None = Field(default=None, min_length=1)
    child_data: CasePartyIdentity | None = None
    caregiver_data: CasePartyIdentity | None = None
    respondent_data: CasePartyIdentity | None = None
    child_summary: str | None = None
    caregiver_summary: str | None = None
    respondent_summary: str | None = None
    claim_summary: str | None = None
    goal: CaseGoal | None = None


class CaseDetailResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: UUID
    control_number: str
    claimant_role: ClaimantRole
    goal: CaseGoal
    status: CaseStatus
    narrative_text: str
    child_data: CasePartyIdentity | None = None
    caregiver_data: CasePartyIdentity | None = None
    respondent_data: CasePartyIdentity | None = None
    child_summary: str | None = None
    caregiver_summary: str | None = None
    respondent_summary: str | None = None
    claim_summary: str | None = None
    evidence_count: int = 0
    last_checklist_trace: WorkflowTraceResponse | None = None
    last_dossier_trace: WorkflowTraceResponse | None = None
    created_at: datetime
    updated_at: datetime


class CaseListItemResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: UUID
    control_number: str
    claimant_role: ClaimantRole
    goal: CaseGoal
    status: CaseStatus
    narrative_preview: str
    evidence_count: int = 0
    created_at: datetime
    updated_at: datetime


class CaseListResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[CaseListItemResponse]
    total: int


class CaseEvidenceCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    evidence_type: EvidenceType
    file_name: str | None = None
    mime_type: str | None = None
    description: str | None = None


class WorkflowTraceStatus(StrEnum):
    COMPLETED = "completed"


class WorkflowTraceStepStatus(StrEnum):
    COMPLETED = "completed"
    SKIPPED = "skipped"


class WorkflowTraceStep(BaseModel):
    model_config = ConfigDict(extra="forbid")

    step_key: str
    agent: str
    status: WorkflowTraceStepStatus
    summary: str
    target: str
    output_fields: list[str] = Field(default_factory=list)


class WorkflowTraceResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    trace_id: UUID
    workflow: str
    orchestrator: str
    trigger: str
    status: WorkflowTraceStatus
    started_at: datetime
    completed_at: datetime
    steps: list[WorkflowTraceStep]


class StructuredChatSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    interlocutors: list[str]
    dates: list[str]
    times: list[str]
    key_messages: list[str]
    payment_promises: list[str]


class CaseEvidenceResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    evidence_id: UUID
    case_id: UUID
    evidence_type: EvidenceType
    file_name: str | None = None
    mime_type: str | None = None
    description: str | None = None
    normalized_file_name: str | None = None
    normalized_mime_type: str | None = None
    has_normalized_audio: bool = False
    classification_label: str | None = None
    classification_confidence: str | None = None
    classification_rationale: str | None = None
    annex_title: str | None = None
    original_download_path: str | None = None
    normalized_download_path: str | None = None
    structured_chat: StructuredChatSummary | None = None
    extracted_text: str | None = None
    transcription_text: str | None = None
    workflow_trace: WorkflowTraceResponse | None = None
    created_at: datetime


class CaseChecklistEvaluationResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ready_for_draft: bool
    missing_critical: list[str]
    missing_recommended: list[str]
    warnings: list[str]
    next_step: str
    workflow_trace: WorkflowTraceResponse | None = None


class CaseDossierSection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str
    content: str


class CaseDossierGenerateResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: UUID
    control_number: str
    status: CaseStatus
    file_name: str
    evidence_count: int
    annex_count: int
    citations_count: int
    download_path: str
    sections: list[CaseDossierSection]
    workflow_trace: WorkflowTraceResponse | None = None
