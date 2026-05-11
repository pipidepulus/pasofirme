from types import SimpleNamespace

from src.repositories.case_repository import CaseRepository
from src.schemas.cases import CaseIntakeUpdateRequest, CasePartyIdentity, PartyDocumentType
from src.services.expediente_checklist_service import ExpedienteChecklistService
from src.services.case_service import CaseService


class FakeUpdateResult:
    def first(self):
        return {"id": "case-id"}


class FakeSession:
    def __init__(self) -> None:
        self.last_query = ""
        self.last_params = {}

    def execute(self, query, params=None):
        self.last_query = str(query)
        self.last_params = params or {}
        return FakeUpdateResult()

    def commit(self):
        return None


def test_repository_falls_back_to_metadata_when_party_columns_are_missing() -> None:
    session = FakeSession()
    repository = CaseRepository(session)
    repository._supports_party_data_columns = lambda: False  # type: ignore[method-assign]
    repository.get_case = lambda case_id: {"id": case_id}  # type: ignore[method-assign]

    repository.update_intake(
        "case-id",
        CaseIntakeUpdateRequest(
            child_data=CasePartyIdentity(
                full_name="Pedro Perez",
                document_type=PartyDocumentType.REGISTRO_CIVIL,
                document_number="12345",
            )
        ),
    )

    assert "metadata = COALESCE(metadata, '{}'::jsonb) || CAST(:metadata_patch AS jsonb)" in session.last_query
    assert "child_data" in session.last_params["metadata_patch"]


def test_case_service_reads_party_data_from_metadata_fallback() -> None:
    service = CaseService(SimpleNamespace())

    detail = service._to_detail(
        {
            "id": "00000000-0000-0000-0000-000000000001",
            "control_number": 1,
            "claimant_role": "madre_cuidadora",
            "goal": "judicial_demand",
            "status": "draft",
            "narrative_text": "Relato",
            "metadata": {
                "child_data": {
                    "full_name": "Pedro Perez",
                    "document_type": "registro_civil",
                    "document_number": "12345",
                    "relationship_to_child": "",
                    "contact_phone": "",
                    "contact_email": "",
                    "address": "",
                    "notes": "",
                }
            },
            "child_summary": None,
            "caregiver_summary": None,
            "respondent_summary": None,
            "claim_summary": None,
            "evidence_count": 0,
            "created_at": "2026-03-31T00:00:00",
            "updated_at": "2026-03-31T00:00:00",
        }
    )

    assert detail.child_data is not None
    assert detail.child_data.full_name == "Pedro Perez"
    assert detail.child_data.document_number == "12345"


def test_checklist_reads_party_data_from_metadata_fallback() -> None:
    class FakeChecklistRepository:
        def get_case(self, case_id):
            return {
                "id": case_id,
                "narrative_text": "La madre solicita alimentos para el menor Pedro Perez frente al demandado Carlos Perez.",
                "respondent_summary": "Carlos Perez, padre del menor",
                "metadata": {
                    "child_data": {
                        "full_name": "Pedro Perez",
                        "document_type": "registro_civil",
                        "document_number": "12345",
                    },
                    "caregiver_data": {
                        "full_name": "Maria Perez",
                        "document_type": "cedula_ciudadania",
                        "document_number": "99999",
                    },
                },
            }

        def list_case_evidence(self, case_id):
            return [
                {"evidence_type": "civil_registry", "transcription_text": None, "extracted_text": "Registro civil de Pedro Perez"},
                {"evidence_type": "identity_document", "transcription_text": None, "extracted_text": "Cedula Maria Perez"},
            ]

        def update_status(self, case_id, status):
            return None

    service = ExpedienteChecklistService(FakeChecklistRepository(), SimpleNamespace())

    result = service.evaluate("case-id")

    assert "identificacion minima del menor" not in result.missing_critical
    assert "identificacion de la persona solicitante" not in result.missing_critical