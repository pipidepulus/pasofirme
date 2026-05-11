from src.schemas.cases import EvidenceType
from src.services.evidence_moderation_service import EvidenceModerationService


def test_evidence_moderation_allows_profane_chat_as_evidence() -> None:
    service = EvidenceModerationService()

    result = service.evaluate(
        evidence_type=EvidenceType.CHAT_CAPTURE,
        description="Ese hp no responde y me dice que no me va a pagar.",
        extracted_text="Madre: pague. Padre: no joda, hp, no le voy a consignar nada.",
        transcription_text=None,
    )

    assert result["moderation_scope"] == "evidence"
    assert result["should_block"] is False
    assert result["evidentiary_language_allowed"] is True
    assert result["contains_profanity"] is True


def test_evidence_moderation_keeps_threatening_audio_transcription_as_evidence() -> None:
    service = EvidenceModerationService()

    result = service.evaluate(
        evidence_type=EvidenceType.AUDIO_WHATSAPP,
        description=None,
        extracted_text=None,
        transcription_text="Si sigue molestando, te voy a pegar y no le pago nada al niño.",
    )

    assert result["should_block"] is False
    assert result["evidentiary_language_allowed"] is True
    assert result["contains_threats"] is True


def test_evidence_moderation_marks_clean_document_without_blocking() -> None:
    service = EvidenceModerationService()

    result = service.evaluate(
        evidence_type=EvidenceType.PDF_DOCUMENT,
        description="Registro civil legible",
        extracted_text="Republica de Colombia Registro Civil de Nacimiento",
        transcription_text=None,
    )

    assert result["should_block"] is False
    assert result["contains_profanity"] is False
    assert result["contains_threats"] is False