import asyncio
from datetime import datetime
from uuid import uuid4

import pytest

from src.agents.case_data_projection_agent import CaseDataProjectionAgent
from src.agents.checklist_agent import ChecklistAgent
from src.agents.dossier_agent import DossierAgent
from src.agents.evidence_intake_agent import EvidenceIntakeAgent
from src.orchestrator.case_workflow_orchestrator import CaseWorkflowOrchestrator
from src.schemas.cases import (
    CaseChecklistEvaluationResponse,
    CaseDetailResponse,
    CaseDossierGenerateResponse,
    CaseDossierSection,
    CaseEvidenceCreateRequest,
)


CASE_ID = uuid4()


class StubCaseService:
    def __init__(self, *, exists: bool = True) -> None:
        self.exists = exists
        self.updated_payloads = []
        self.metadata_updates = []

    def get_case(self, case_id):
        if not self.exists or case_id != CASE_ID:
            return None
        timestamp = datetime(2026, 4, 2, 12, 0, 0)
        return CaseDetailResponse(
            case_id=CASE_ID,
            control_number="PF-000001",
            claimant_role="madre_cuidadora",
            goal="judicial_demand",
            status="draft",
            narrative_text="Relato del caso",
            evidence_count=0,
            created_at=timestamp,
            updated_at=timestamp,
        )

    def update_intake(self, case_id, payload):
        self.updated_payloads.append(payload)
        return self.get_case(case_id)

    def update_metadata(self, case_id, metadata_patch):
        self.metadata_updates.append(metadata_patch)
        return self.get_case(case_id)


class StubEvidenceAnalysisService:
    async def analyze_upload(self, payload, upload):
        return {
            "binary_content": b"audio",
            "normalized_file_name": "relato.mp3",
            "normalized_mime_type": "audio/mpeg",
            "normalized_binary_content": b"mp3-audio",
            "extracted_text": "texto extraido",
            "transcription_text": "transcripcion simulada",
            "classification_label": "captura_chat_whatsapp",
            "classification_confidence": "alta",
            "classification_rationale": "OCR con patron fuerte de mensajeria.",
            "annex_title": "captura chat whatsapp - relato.ogg",
            "structured_chat": None,
            "moderation": {
                "moderation_scope": "evidence",
                "should_block": False,
                "evidentiary_language_allowed": True,
                "contains_profanity": False,
                "contains_threats": False,
                "rationale": "Sin bloqueo.",
            },
            "derived_case_data": {
                "caregiver_data": {
                    "full_name": "Maria Perez",
                    "document_type": "cedula_ciudadania",
                    "document_number": "1234567890",
                }
            },
        }


class StubEvidenceRepository:
    def create_evidence(self, **kwargs):
        return {
            "id": uuid4(),
            "case_id": kwargs["case_id"],
            "evidence_type": kwargs["evidence_type"],
            "file_name": kwargs["file_name"],
            "mime_type": kwargs["mime_type"],
            "description": kwargs["description"],
            "normalized_file_name": kwargs["normalized_file_name"],
            "normalized_mime_type": kwargs["normalized_mime_type"],
            "normalized_binary_content": kwargs["normalized_binary_content"],
            "metadata": kwargs["metadata"],
            "extracted_text": kwargs["extracted_text"],
            "transcription_text": kwargs["transcription_text"],
            "created_at": datetime(2026, 4, 2, 12, 0, 0),
        }

    def update_metadata(self, case_id, evidence_id, metadata_patch):
        record = self.create_evidence(
            case_id=case_id,
            evidence_type="audio_case_narration",
            file_name="relato.ogg",
            mime_type="audio/ogg",
            description="Relato por audio",
            normalized_file_name="relato.mp3",
            normalized_mime_type="audio/mpeg",
            normalized_binary_content=b"mp3-audio",
            extracted_text="texto extraido",
            transcription_text="transcripcion simulada",
            metadata={
                "classification_label": "captura_chat_whatsapp",
                "classification_confidence": "alta",
                "classification_rationale": "OCR con patron fuerte de mensajeria.",
                "annex_title": "captura chat whatsapp - relato.ogg",
            },
        )
        record["id"] = evidence_id
        record["metadata"] = {**record["metadata"], **metadata_patch}
        return record


class StubChecklistService:
    def evaluate(self, case_id):
        return CaseChecklistEvaluationResponse(
            ready_for_draft=True,
            missing_critical=[],
            missing_recommended=[],
            warnings=[],
            next_step="generate_draft",
        )


class StubDossierService:
    def generate(self, case_id):
        return CaseDossierGenerateResponse(
            case_id=CASE_ID,
            control_number="PF-000001",
            status="ready_for_review",
            file_name="expediente_PF-000001.docx",
            evidence_count=1,
            annex_count=1,
            citations_count=2,
            download_path=f"/cases/{CASE_ID}/dossier/download",
            sections=[CaseDossierSection(title="Hechos", content="Relato del caso")],
        )

    def build_docx(self, case_id):
        return (b"docx-bytes", "expediente_PF-000001.docx")


def build_orchestrator(case_service: StubCaseService) -> CaseWorkflowOrchestrator:
    return CaseWorkflowOrchestrator(
        case_service=case_service,
        evidence_intake_agent=EvidenceIntakeAgent(
            StubEvidenceAnalysisService(),
            __import__("src.services.metadata_sanitization_service", fromlist=["MetadataSanitizationService"]).MetadataSanitizationService(),
            StubEvidenceRepository(),
        ),
        case_data_projection_agent=CaseDataProjectionAgent(case_service),
        checklist_agent=ChecklistAgent(StubChecklistService()),
        dossier_agent=DossierAgent(StubDossierService()),
    )


def test_ingest_case_evidence_uses_agents_and_projects_case_data() -> None:
    case_service = StubCaseService()
    orchestrator = build_orchestrator(case_service)

    result = asyncio.run(
        orchestrator.ingest_case_evidence(
            case_id=CASE_ID,
            payload=CaseEvidenceCreateRequest(
                evidence_type="audio_case_narration",
                file_name="relato.ogg",
                mime_type="audio/ogg",
                description="Relato por audio",
            ),
            upload=None,
        )
    )

    assert result.record["transcription_text"] == "transcripcion simulada"
    assert len(case_service.updated_payloads) == 1
    assert case_service.updated_payloads[0].caregiver_data is not None
    assert case_service.updated_payloads[0].caregiver_data.full_name == "Maria Perez"
    assert result.workflow_trace.workflow == "case_evidence_ingestion"


def test_orchestrator_rejects_unknown_case_before_running_agents() -> None:
    orchestrator = build_orchestrator(StubCaseService(exists=False))

    with pytest.raises(ValueError, match="Case not found"):
        asyncio.run(
            orchestrator.ingest_case_evidence(
                case_id=CASE_ID,
                payload=CaseEvidenceCreateRequest(
                    evidence_type="audio_case_narration",
                    file_name="relato.ogg",
                    mime_type="audio/ogg",
                    description="Relato por audio",
                ),
                upload=None,
            )
        )


def test_orchestrator_delegates_checklist_and_dossier() -> None:
    case_service = StubCaseService()
    orchestrator = build_orchestrator(case_service)

    checklist = orchestrator.evaluate_case_checklist(CASE_ID)
    dossier = orchestrator.generate_case_dossier(CASE_ID)
    payload, file_name = orchestrator.build_case_dossier(CASE_ID)

    assert checklist.ready_for_draft is True
    assert checklist.workflow_trace is not None
    assert dossier.file_name == "expediente_PF-000001.docx"
    assert dossier.workflow_trace is not None
    assert payload == b"docx-bytes"
    assert file_name == "expediente_PF-000001.docx"
    assert len(case_service.metadata_updates) == 2