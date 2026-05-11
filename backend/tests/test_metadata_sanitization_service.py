from src.services.metadata_sanitization_service import MetadataSanitizationService


def test_metadata_sanitizer_removes_forbidden_literal_content_keys() -> None:
    service = MetadataSanitizationService()

    result = service.sanitize(
        {
            "classification_label": "chat_capture",
            "extracted_text": "texto OCR completo",
            "transcription_text": "transcripcion completa",
            "ocr_text": "otro duplicado",
        }
    )

    assert result == {"classification_label": "chat_capture"}


def test_metadata_sanitizer_removes_large_duplicate_text_values_even_with_safe_key() -> None:
    service = MetadataSanitizationService()
    long_text = " ".join(["palabra"] * 80)

    result = service.sanitize(
        {
            "classification_rationale": "Clasificacion valida.",
            "notes": long_text,
        }
    )

    assert result == {"classification_rationale": "Clasificacion valida."}