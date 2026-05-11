from io import BytesIO
from uuid import uuid4

from docx import Document

from src.schemas.cases import CaseChecklistEvaluationResponse, CaseDetailResponse
from src.schemas.kb import KbCitation
from src.services.dossier_generation_service import DossierGenerationService


CASE_ID = uuid4()


class FakeCaseRepository:
    def list_case_evidence(self, case_id):
        assert case_id == CASE_ID
        return [
            {
                "evidence_type": "chat_capture",
                "file_name": "chat.png",
                "mime_type": "image/png",
                "normalized_file_name": None,
                "transcription_text": None,
                "extracted_text": "Te pago la otra semana.",
                "metadata": {
                    "annex_title": "captura chat whatsapp - chat.png",
                    "classification_label": "captura_chat_whatsapp",
                },
            },
            {
                "evidence_type": "audio_case_narration",
                "file_name": "relato.ogg",
                "mime_type": "audio/ogg",
                "normalized_file_name": "relato.mp3",
                "transcription_text": "El padre promete pagar pero no cumple.",
                "extracted_text": None,
                "metadata": {
                    "annex_title": "relato de audio",
                    "classification_label": "audio_case_narration",
                },
            },
        ]


class FakeCaseService:
    def get_case(self, case_id):
        assert case_id == CASE_ID
        return CaseDetailResponse(
            case_id=CASE_ID,
            control_number="PF-000777",
            claimant_role="madre_cuidadora",
            goal="judicial_demand",
            status="ready_for_review",
            narrative_text="El padre dejó de aportar a salud, educación y alimentación del menor.",
            child_data={
                "full_name": "Juan David Rodriguez",
                "document_type": "registro_civil",
                "document_number": "NUIP-123",
                "relationship_to_child": "hijo",
                "contact_phone": "",
                "contact_email": "",
                "address": "",
                "notes": "vive con la madre",
            },
            caregiver_data={
                "full_name": "Maria Rodriguez",
                "document_type": "cedula_ciudadania",
                "document_number": "CC-123",
                "relationship_to_child": "madre",
                "contact_phone": "3001234567",
                "contact_email": "",
                "address": "Bogota",
                "notes": "solicitante principal",
            },
            respondent_data={
                "full_name": "Carlos Perez",
                "document_type": "cedula_ciudadania",
                "document_number": "CC-999",
                "relationship_to_child": "padre",
                "contact_phone": "",
                "contact_email": "",
                "address": "Soacha",
                "notes": "conductor independiente",
            },
            evidence_count=2,
            created_at="2026-03-21T00:00:00",
            updated_at="2026-03-21T00:00:00",
        )


class FakeChecklistService:
    def evaluate(self, case_id):
        assert case_id == CASE_ID
        return CaseChecklistEvaluationResponse(
            ready_for_draft=True,
            missing_critical=[],
            missing_recommended=["soportes de ingresos del obligado"],
            warnings=[],
            next_step="generate_draft",
        )


class FakeKbService:
    def cite_kb(self, payload):
        assert "padre" in payload.query.lower() or "aliment" in payload.query.lower()
        return [
            KbCitation(
                quote="El incumplimiento de la obligación alimentaria genera responsabilidad penal.",
                source_title="Código de Infancia y Adolescencia",
                source_url="kb://local/codigo-infancia-1098",
                document_type="codigo_especial",
                authority="CONGRESO_REPUBLICA",
                jurisdiction="CO",
                score=0.84,
            ),
            KbCitation(
                quote="La cuota alimentaria puede modificarse cuando cambian las necesidades del menor.",
                source_title="Código Civil Colombiano",
                source_url="kb://local/codigo-civil-colombia",
                document_type="codigo_sustantivo",
                authority="CONGRESO_REPUBLICA",
                jurisdiction="CO",
                score=0.79,
            ),
        ]


def test_generate_returns_structured_report_sections() -> None:
    service = DossierGenerationService(
        FakeCaseRepository(),
        FakeCaseService(),
        FakeChecklistService(),
        FakeKbService(),
    )

    response = service.generate(CASE_ID)

    titles = [section.title for section in response.sections]
    assert titles == [
        "I. HECHOS",
        "II. PRETENSIONES",
        "III. PRUEBAS",
        "IV. FUNDAMENTOS DE DERECHO",
        "V. COMPETENCIA Y CUANTIA",
        "VI. NOTIFICACIONES",
    ]
    assert "Juan David Rodriguez" in response.sections[0].content
    assert "Código de Infancia y Adolescencia" in response.sections[3].content
    assert response.citations_count == 2


def test_build_docx_uses_judicial_style_wording() -> None:
    service = DossierGenerationService(
        FakeCaseRepository(),
        FakeCaseService(),
        FakeChecklistService(),
        FakeKbService(),
    )

    payload, file_name = service.build_docx(CASE_ID)
    document = Document(BytesIO(payload))
    text = "\n".join(paragraph.text for paragraph in document.paragraphs)

    assert file_name == "expediente_PF-000777.docx"
    assert "SEÑOR" in text
    assert "REF: DEMANDA JUDICIAL DE ALIMENTOS" in text
    assert "I. HECHOS" in text
    assert "III. PRUEBAS" in text
    assert "IV. FUNDAMENTOS DE DERECHO" in text
    assert "Documento de trabajo para revision juridica" not in text
    assert "Tabla de evidencias y anexos" not in text