from src.schemas.cases import EvidenceType, PartyDocumentType
from src.services.document_identity_extraction_service import DocumentIdentityExtractionService


def test_extract_civil_registry_identity_from_ocr_text() -> None:
    service = DocumentIdentityExtractionService()

    derived = service.extract(
        evidence_type=EvidenceType.CIVIL_REGISTRY,
        extracted_text="""
        REGISTRO CIVIL DE NACIMIENTO
        NOMBRES
        DANI DANIEL
        APELLIDOS
        RODRIGUEZ PEREZ
        NUIP 1234567890
        """,
    )

    assert derived["child_data"]["full_name"] == "Dani Daniel Rodriguez Perez"
    assert derived["child_data"]["document_type"] == PartyDocumentType.REGISTRO_CIVIL.value
    assert derived["child_data"]["document_number"] == "1234567890"


def test_extract_claimant_identity_from_citizenship_card_ocr_text() -> None:
    service = DocumentIdentityExtractionService()

    derived = service.extract(
        evidence_type=EvidenceType.IDENTITY_DOCUMENT,
        extracted_text="""
        REPUBLICA DE COLOMBIA
        CEDULA DE CIUDADANIA
        NUMERO 1234567890
        APELLIDOS PEREZ LOPEZ
        NOMBRES MARIA ELENA
        """,
    )

    assert derived["caregiver_data"]["full_name"] == "Maria Elena Perez Lopez"
    assert derived["caregiver_data"]["document_type"] == PartyDocumentType.CEDULA_CIUDADANIA.value
    assert derived["caregiver_data"]["document_number"] == "1234567890"