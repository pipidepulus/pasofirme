from uuid import uuid4

from fastapi.testclient import TestClient

from src.api.routers.cases import (
    get_case_evidence_repository,
    get_case_service,
    get_dossier_generation_service,
    get_evidence_analysis_service,
    get_expediente_checklist_service,
)
from src.main import app
from src.schemas.cases import (
    CaseChecklistEvaluationResponse,
    CaseCreateResponse,
    CaseDetailResponse,
    CaseDossierGenerateResponse,
    CaseDossierSection,
    CaseListItemResponse,
    CaseListResponse,
)
from src.services.ocr_validation_error import OcrQualityValidationError


CASE_ID = uuid4()


class StubCaseService:
    def __init__(self) -> None:
        self.updated_payloads = []
        self.metadata_updates = []

    def create_case(self, payload):
        return CaseCreateResponse(
            case_id=CASE_ID,
            control_number="PF-000001",
            status="draft",
            next_step="upload_initial_evidence",
        )

    def get_case(self, case_id):
        if case_id != CASE_ID:
            return None
        return CaseDetailResponse(
            case_id=CASE_ID,
            control_number="PF-000001",
            claimant_role="madre_cuidadora",
            goal="judicial_demand",
            status="draft",
            narrative_text="El padre no aporta alimentos",
            evidence_count=1,
            created_at="2026-03-21T00:00:00",
            updated_at="2026-03-21T00:00:00",
        )

    def update_intake(self, case_id, payload):
        self.updated_payloads.append(payload)
        return self.get_case(case_id)

    def update_metadata(self, case_id, metadata_patch):
        self.metadata_updates.append(metadata_patch)
        return self.get_case(case_id)

    def list_cases(self, *, query=None, status=None, limit=20):
        return CaseListResponse(
            items=[
                CaseListItemResponse(
                    case_id=CASE_ID,
                    control_number="PF-000001",
                    claimant_role="madre_cuidadora",
                    goal="judicial_demand",
                    status="draft",
                    narrative_preview="El padre no aporta alimentos desde hace varios meses.",
                    evidence_count=1,
                    created_at="2026-03-21T00:00:00",
                    updated_at="2026-03-21T00:00:00",
                )
            ],
            total=1,
        )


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
            "structured_chat": {
                "interlocutors": ["Madre", "Padre"],
                "dates": ["21/03/2026"],
                "times": ["08:15 pm"],
                "key_messages": ["Padre: manana te pago la cuota"],
                "payment_promises": ["Padre: manana te pago la cuota"],
            },
            "moderation": {
                "moderation_scope": "evidence",
                "should_block": False,
                "evidentiary_language_allowed": True,
                "contains_profanity": True,
                "contains_threats": False,
                "rationale": "El lenguaje fuerte se conserva como evidencia del caso.",
            },
            "derived_case_data": {},
        }


class StubEvidenceRepository:
    def __init__(self) -> None:
        self.last_created_record = None

    def create_evidence(self, **kwargs):
        self.last_created_record = {
            "id": uuid4(),
            "case_id": kwargs["case_id"],
            "evidence_type": kwargs["evidence_type"],
            "file_name": kwargs["file_name"],
            "mime_type": kwargs["mime_type"],
            "description": kwargs["description"],
            "normalized_file_name": kwargs["normalized_file_name"],
            "normalized_mime_type": kwargs["normalized_mime_type"],
            "normalized_binary_content": kwargs["normalized_binary_content"],
            "metadata": {
                "classification_label": kwargs["metadata"]["classification_label"],
                "classification_confidence": kwargs["metadata"]["classification_confidence"],
                "classification_rationale": kwargs["metadata"]["classification_rationale"],
                "annex_title": kwargs["metadata"]["annex_title"],
            },
            "extracted_text": kwargs["extracted_text"],
            "transcription_text": kwargs["transcription_text"],
            "created_at": "2026-03-21T00:00:00",
        }
        return self.last_created_record

    def update_metadata(self, case_id, evidence_id, metadata_patch):
        record = dict(self.last_created_record or self.list_case_evidence(case_id)[0])
        record["id"] = evidence_id
        record["metadata"] = {**record["metadata"], **metadata_patch}
        self.last_created_record = record
        return record

    def list_case_evidence(self, case_id):
        return [
            {
                "id": uuid4(),
                "case_id": case_id,
                "evidence_type": "chat_capture",
                "file_name": "chat.png",
                "mime_type": "image/png",
                "description": "captura",
                "normalized_file_name": None,
                "normalized_mime_type": None,
                "normalized_binary_content": None,
                "binary_content": b"png-bytes",
                "metadata": {
                    "classification_label": "captura_chat_whatsapp",
                    "classification_confidence": "alta",
                    "classification_rationale": "OCR con patron fuerte de mensajeria.",
                    "annex_title": "captura chat whatsapp - chat.png",
                    "structured_chat": {
                        "interlocutors": ["Madre", "Padre"],
                        "dates": ["21/03/2026"],
                        "times": ["08:15 pm"],
                        "key_messages": ["Padre: manana te pago la cuota"],
                        "payment_promises": ["Padre: manana te pago la cuota"],
                    },
                },
                "extracted_text": "texto de chat",
                "transcription_text": None,
                "created_at": "2026-03-21T00:00:00",
            }
        ]

    def get_evidence(self, case_id, evidence_id):
        record = self.list_case_evidence(case_id)[0]
        record["id"] = evidence_id
        return record


class StubChecklistService:
    def evaluate(self, case_id):
        return CaseChecklistEvaluationResponse(
            ready_for_draft=False,
            missing_critical=["registro civil del menor"],
            missing_recommended=["soportes de gastos del menor"],
            warnings=[],
            next_step="upload_missing_evidence",
        )


class StubDossierGenerationService:
    def generate(self, case_id):
        return CaseDossierGenerateResponse(
            case_id=CASE_ID,
            control_number="PF-000001",
            status="draft",
            file_name="expediente_PF-000001.docx",
            evidence_count=1,
            annex_count=1,
            citations_count=2,
            download_path=f"/cases/{CASE_ID}/dossier/download",
            sections=[CaseDossierSection(title="Hechos", content="Relato del caso")],
        )

    def build_docx(self, case_id):
        return (b"docx-bytes", "expediente_PF-000001.docx")


def test_create_case_route_creates_case():
    app.dependency_overrides[get_case_service] = lambda: StubCaseService()
    client = TestClient(app)

    response = client.post(
        "/cases",
        json={
            "claimant_role": "madre_cuidadora",
            "narrative_text": "El padre no aporta alimentos",
            "goal": "judicial_demand",
        },
    )

    assert response.status_code == 201
    assert response.json()["control_number"] == "PF-000001"
    app.dependency_overrides.clear()


def test_create_case_route_accepts_narrative_with_profane_or_threatening_language() -> None:
    app.dependency_overrides[get_case_service] = lambda: StubCaseService()
    client = TestClient(app)

    response = client.post(
        "/cases",
        json={
            "claimant_role": "madre_cuidadora",
            "narrative_text": "El papa me dijo que no joda, que no va a pagar y que me va a pegar si sigo insistiendo.",
            "goal": "judicial_demand",
        },
    )

    assert response.status_code == 201
    assert response.json()["control_number"] == "PF-000001"
    app.dependency_overrides.clear()


def test_list_cases_route_returns_cards():
    app.dependency_overrides[get_case_service] = lambda: StubCaseService()
    client = TestClient(app)

    response = client.get("/cases?q=PF-000001")

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["control_number"] == "PF-000001"
    app.dependency_overrides.clear()


def test_upload_case_audio_returns_transcription():
    app.dependency_overrides[get_case_service] = lambda: StubCaseService()
    app.dependency_overrides[get_evidence_analysis_service] = lambda: StubEvidenceAnalysisService()
    app.dependency_overrides[get_case_evidence_repository] = lambda: StubEvidenceRepository()
    client = TestClient(app)

    response = client.post(
        f"/cases/{CASE_ID}/evidence",
        data={"evidence_type": "audio_case_narration", "description": "Relato por audio"},
        files={"file": ("relato.ogg", b"audio", "audio/ogg")},
    )

    assert response.status_code == 200
    assert response.json()["transcription_text"] == "transcripcion simulada"
    assert response.json()["normalized_file_name"] == "relato.mp3"
    assert response.json()["has_normalized_audio"] is True
    assert response.json()["classification_label"] == "captura_chat_whatsapp"
    assert response.json()["workflow_trace"]["workflow"] == "case_evidence_ingestion"
    app.dependency_overrides.clear()


def test_upload_case_evidence_persists_evidentiary_language_flags():
    captured: dict = {}

    class CapturingEvidenceRepository(StubEvidenceRepository):
        def create_evidence(self, **kwargs):
            captured.update(kwargs["metadata"])
            return super().create_evidence(**kwargs)

    app.dependency_overrides[get_case_service] = lambda: StubCaseService()
    app.dependency_overrides[get_evidence_analysis_service] = lambda: StubEvidenceAnalysisService()
    app.dependency_overrides[get_case_evidence_repository] = lambda: CapturingEvidenceRepository()
    client = TestClient(app)

    response = client.post(
        f"/cases/{CASE_ID}/evidence",
        data={"evidence_type": "chat_capture", "description": "Ese hp no me paga"},
        files={"file": ("chat.png", b"fake-image", "image/png")},
    )

    assert response.status_code == 200
    assert captured["moderation_scope"] == "evidence"
    assert captured["should_block_as_generated_content"] is False
    assert captured["evidentiary_language_allowed"] is True
    assert captured["contains_profanity"] is True
    assert "extracted_text" not in captured
    assert "transcription_text" not in captured
    app.dependency_overrides.clear()


def test_upload_identity_document_updates_case_from_extracted_document_data():
    case_service = StubCaseService()

    class DerivedEvidenceAnalysisService(StubEvidenceAnalysisService):
        async def analyze_upload(self, payload, upload):
            result = await super().analyze_upload(payload, upload)
            result["derived_case_data"] = {
                "caregiver_data": {
                    "full_name": "Maria Perez",
                    "document_type": "cedula_ciudadania",
                    "document_number": "1234567890",
                }
            }
            return result

    app.dependency_overrides[get_case_service] = lambda: case_service
    app.dependency_overrides[get_evidence_analysis_service] = lambda: DerivedEvidenceAnalysisService()
    app.dependency_overrides[get_case_evidence_repository] = lambda: StubEvidenceRepository()
    client = TestClient(app)

    response = client.post(
        f"/cases/{CASE_ID}/evidence",
        data={"evidence_type": "identity_document", "description": "Cédula de la solicitante"},
        files={"file": ("cedula.png", b"fake-image", "image/png")},
    )

    assert response.status_code == 200
    assert len(case_service.updated_payloads) == 1
    assert case_service.updated_payloads[0].caregiver_data is not None
    assert case_service.updated_payloads[0].caregiver_data.full_name == "Maria Perez"
    assert case_service.updated_payloads[0].caregiver_data.document_number == "1234567890"
    app.dependency_overrides.clear()


def test_list_case_evidence_returns_download_paths():
    app.dependency_overrides[get_case_service] = lambda: StubCaseService()
    app.dependency_overrides[get_case_evidence_repository] = lambda: StubEvidenceRepository()
    client = TestClient(app)

    response = client.get(f"/cases/{CASE_ID}/evidence")

    assert response.status_code == 200
    assert response.json()[0]["classification_label"] == "captura_chat_whatsapp"
    assert response.json()[0]["original_download_path"].endswith("variant=original")
    assert response.json()[0]["structured_chat"]["payment_promises"] == ["Padre: manana te pago la cuota"]
    assert response.json()[0]["workflow_trace"] is None
    app.dependency_overrides.clear()


def test_download_case_evidence_returns_original_attachment():
    app.dependency_overrides[get_case_evidence_repository] = lambda: StubEvidenceRepository()
    client = TestClient(app)

    response = client.get(f"/cases/{CASE_ID}/evidence/{uuid4()}/download?variant=original")

    assert response.status_code == 200
    assert response.headers["content-disposition"].startswith("attachment; filename=")
    app.dependency_overrides.clear()


def test_upload_case_evidence_returns_422_for_low_quality_ocr() -> None:
    class RejectingEvidenceAnalysisService:
        async def analyze_upload(self, payload, upload):
            raise OcrQualityValidationError()

    app.dependency_overrides[get_case_service] = lambda: StubCaseService()
    app.dependency_overrides[get_evidence_analysis_service] = lambda: RejectingEvidenceAnalysisService()
    client = TestClient(app)

    response = client.post(
        f"/cases/{CASE_ID}/evidence",
        data={"evidence_type": "identity_document", "description": "Documento borroso"},
        files={"file": ("cedula.png", b"fake-image", "image/png")},
    )

    assert response.status_code == 422
    assert response.json()["detail"].startswith("Documento invalido por calidad")
    app.dependency_overrides.clear()


def test_evaluate_case_checklist_returns_gaps():
    case_service = StubCaseService()
    app.dependency_overrides[get_case_service] = lambda: case_service
    app.dependency_overrides[get_expediente_checklist_service] = lambda: StubChecklistService()
    client = TestClient(app)

    response = client.post(f"/cases/{CASE_ID}/checklist/evaluate")

    assert response.status_code == 200
    assert response.json()["missing_critical"] == ["registro civil del menor"]
    assert response.json()["workflow_trace"]["workflow"] == "case_checklist_evaluation"
    assert case_service.metadata_updates[0]["last_checklist_trace"]["workflow"] == "case_checklist_evaluation"
    app.dependency_overrides.clear()


def test_generate_dossier_returns_sections():
    case_service = StubCaseService()
    app.dependency_overrides[get_case_service] = lambda: case_service
    app.dependency_overrides[get_dossier_generation_service] = lambda: StubDossierGenerationService()
    client = TestClient(app)

    response = client.post(f"/cases/{CASE_ID}/dossier/generate")

    assert response.status_code == 200
    assert response.json()["file_name"] == "expediente_PF-000001.docx"
    assert response.json()["sections"][0]["title"] == "Hechos"
    assert response.json()["workflow_trace"]["workflow"] == "case_dossier_generation"
    assert case_service.metadata_updates[0]["last_dossier_trace"]["workflow"] == "case_dossier_generation"
    app.dependency_overrides.clear()


def test_download_dossier_returns_docx_attachment():
    app.dependency_overrides[get_dossier_generation_service] = lambda: StubDossierGenerationService()
    client = TestClient(app)

    response = client.get(f"/cases/{CASE_ID}/dossier/download")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith(
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )
    assert response.headers["content-disposition"] == 'attachment; filename="expediente_PF-000001.docx"'
    app.dependency_overrides.clear()