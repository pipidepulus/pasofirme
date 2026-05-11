try:
    import dramatiq
except ImportError:
    dramatiq = None

from src.core.config import get_settings
from src.core.queue import broker as _broker  # noqa: F401
from src.core.database import SessionLocal
from src.queues.queue_names import KB_INGEST_QUEUE
from src.repositories.kb_repository import KbChunkRepository
from src.repositories.kb_source_repository import KbSourceRepository
from src.schemas.kb import KbIngestTask
from src.services.content_extraction_service import ContentExtractionService
from src.services.embedding_service import EmbeddingService
from src.services.kb_ingestion_service import KbIngestionService
from src.services.kb_service import KbService


def _run_ingestion(payload: KbIngestTask) -> None:
    session = SessionLocal()
    try:
        source_repository = KbSourceRepository(session)
        chunk_repository = KbChunkRepository(session)
        settings = get_settings()
        kb_service = KbService(source_repository, chunk_repository, EmbeddingService(settings))
        service = KbIngestionService(settings, source_repository, kb_service, ContentExtractionService())
        service.ingest_source(payload)
    finally:
        session.close()


if dramatiq is not None:

    @dramatiq.actor(queue_name=KB_INGEST_QUEUE)
    def kb_ingest_actor(source_id: str, authority: str, source_url: str) -> None:
        _run_ingestion(
            KbIngestTask(source_id=source_id, authority=authority, source_url=source_url)
        )


def enqueue_kb_ingest(payload: KbIngestTask) -> None:
    if dramatiq is None:
        raise RuntimeError("dramatiq is required to enqueue kb.ingest tasks")
    kb_ingest_actor.send(**payload.model_dump(mode="json"))