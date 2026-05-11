from src.core.config import Settings
from src.services.embedding_service import EmbeddingService


def test_fallback_embedding_has_expected_dimension_and_is_stable() -> None:
    settings = Settings(OPENAI_API_KEY=None)
    service = EmbeddingService(settings)

    first = service.embed_query("manutencion familiar en colombia")
    second = service.embed_query("manutencion familiar en colombia")

    assert len(first) == settings.kb_embedding_dimensions
    assert first == second
    assert any(value != 0 for value in first)